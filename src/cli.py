import typer
from typing_extensions import Annotated
from pathlib import Path

from src.core.config import PHOTOS_PATH, MAX_CONCURRENT
from src.core.database import init_db, get_session, Photo
from src.core.scanner import scan_photos, get_uncaptioned_photos
from src.core.processor import PhotoProcessor

app = typer.Typer(help="VisioPilot - AI照片管理工具")


@app.command()
def init():
    """初始化数据库"""
    init_db()
    typer.echo("数据库初始化完成")


@app.command()
def scan(
    path: Annotated[str, typer.Option("--path", "-p", help="照片目录路径")] = None,
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="显示详细信息")] = False
):
    """扫描照片目录"""
    photos_path = path or PHOTOS_PATH
    
    if not Path(photos_path).exists():
        typer.echo(f"错误: 目录不存在: {photos_path}", err=True)
        raise typer.Exit(1)
    
    all_photos = scan_photos(photos_path)
    typer.echo(f"扫描完成: 共发现 {len(all_photos)} 张照片")
    
    if verbose:
        session = get_session()
        try:
            existing = session.query(Photo).count()
            typer.echo(f"数据库中已有: {existing} 张")
            typer.echo(f"待处理: {len(all_photos) - existing} 张")
        finally:
            session.close()


@app.command()
def status():
    """显示数据库状态"""
    session = get_session()
    try:
        total = session.query(Photo).count()
        with_desc = session.query(Photo).filter(Photo.description != None).count()
        
        typer.echo(f"数据库状态:")
        typer.echo(f"  总照片数: {total}")
        typer.echo(f"  已处理: {with_desc}")
        typer.echo(f"  未处理: {total - with_desc}")
    finally:
        session.close()


@app.command()
def process(
    path: Annotated[str, typer.Option("--path", "-p", help="照片目录路径")] = None,
    workers: Annotated[int, typer.Option("--workers", "-w", help="并发数")] = None,
    limit: Annotated[int, typer.Option("--limit", "-l", help="处理数量限制")] = None
):
    """处理未标注的照片"""
    photos_path = path or PHOTOS_PATH
    max_workers = workers or MAX_CONCURRENT
    
    processor = PhotoProcessor(photos_path=photos_path, max_concurrent=max_workers)
    
    uncaptioned = get_uncaptioned_photos(photos_path)
    if limit:
        uncaptioned = uncaptioned[:limit]
    
    total = len(uncaptioned)
    if total == 0:
        typer.echo("没有需要处理的照片")
        return
    
    typer.echo(f"开始处理 {total} 张照片 (并发数: {max_workers})...")
    
    processed = 0
    for full_path, file_name, file_hash in uncaptioned:
        try:
            processor.process_photo(full_path, file_name, file_hash)
            processed += 1
            typer.echo(f"[{processed}/{total}] 完成: {file_name}")
        except Exception as e:
            typer.echo(f"[{processed}/{total}] 失败: {file_name} - {e}", err=True)
    
    typer.echo(f"处理完成: {processed}/{total}")


@app.command()
def list_photos(
    search: Annotated[str, typer.Argument(help="搜索关键词")] = "",
    limit: Annotated[int, typer.Option("--limit", "-l", help="显示数量限制")] = 20
):
    """列出数据库中的照片"""
    session = get_session()
    try:
        query = session.query(Photo)
        
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                (Photo.description.like(search_term)) | 
                (Photo.tags.like(search_term)) |
                (Photo.file_name.like(search_term))
            )
        
        photos = query.limit(limit).all()
        
        if not photos:
            typer.echo("没有找到匹配的照片")
            return
        
        for photo in photos:
            typer.echo(f"\n{photo.file_name}")
            typer.echo(f"  路径: {photo.file_path}")
            typer.echo(f"  描述: {photo.description or 'N/A'}")
            typer.echo(f"  标签: {', '.join(photo.get_tags()) if photo.get_tags() else 'N/A'}")
    finally:
        session.close()


if __name__ == "__main__":
    app()
