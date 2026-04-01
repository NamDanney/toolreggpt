"""
Script dọn dẹp output folder
- Xóa tất cả screenshots (.png)
- Xóa tất cả account JSON files (account_*.json)
- Giữ lại: batch_accounts_*.txt và proxy_auth_*.zip
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import OUTPUT_DIR
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def cleanup_output_folder(dry_run: bool = False) -> dict:
    """
    Dọn dẹp output folder
    
    Args:
        dry_run: Nếu True, chỉ hiển thị những gì sẽ xóa (không xóa thật)
        
    Returns:
        Dict thống kê: {deleted_png, deleted_json, kept_files}
    """
    deleted_png = 0
    deleted_json = 0
    kept_files = []
    
    logger.info(f"{'[DRY RUN] ' if dry_run else ''}Starting cleanup of: {OUTPUT_DIR}")
    
    # Lấy tất cả files trong output
    all_files = list(OUTPUT_DIR.glob("*"))
    
    for file in all_files:
        # Bỏ qua thư mục
        if file.is_dir():
            continue
        
        filename = file.name
        
        # ✅ Xóa PNG files (screenshots)
        if filename.endswith('.png'):
            if dry_run:
                logger.info(f"   [WOULD DELETE] {filename}")
            else:
                file.unlink()
                logger.info(f"   🗑️ Deleted: {filename}")
            deleted_png += 1
        
        # ✅ Xóa account JSON files
        elif filename.startswith('account_') and filename.endswith('.json'):
            if dry_run:
                logger.info(f"   [WOULD DELETE] {filename}")
            else:
                file.unlink()
                logger.info(f"   🗑️ Deleted: {filename}")
            deleted_json += 1
        
        # ✅ Giữ lại batch_accounts và proxy_auth
        else:
            kept_files.append(filename)
            logger.debug(f"   ✅ Kept: {filename}")
    
    # Summary
    logger.info("\n" + "="*70)
    logger.info(f"{'[DRY RUN] ' if dry_run else ''}CLEANUP SUMMARY")
    logger.info("="*70)
    logger.info(f"🗑️  Deleted PNG files: {deleted_png}")
    logger.info(f"🗑️  Deleted JSON files: {deleted_json}")
    logger.info(f"✅ Kept files: {len(kept_files)}")
    
    if kept_files:
        logger.info("\nFiles kept:")
        for f in kept_files:
            logger.info(f"   - {f}")
    
    logger.info("="*70)
    
    return {
        'deleted_png': deleted_png,
        'deleted_json': deleted_json,
        'kept_files': kept_files
    }


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Cleanup output folder")
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview what would be deleted (do not actually delete)'
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='Skip confirmation prompt'
    )
    
    args = parser.parse_args()
    
    print("="*70)
    print("OUTPUT FOLDER CLEANUP TOOL")
    print("="*70)
    print(f"Target folder: {OUTPUT_DIR}")
    print("\nWill delete:")
    print("  - All .png files (screenshots)")
    print("  - All account_*.json files")
    print("\nWill keep:")
    print("  - batch_accounts_*.txt")
    print("  - proxy_auth_*.zip")
    print("  - logs/ folder")
    print("="*70)
    
    if not args.force and not args.dry_run:
        confirm = input("\n⚠️  Continue? (y/n): ").strip().lower()
        if confirm != 'y':
            print("❌ Cancelled!")
            exit(0)
    
    # Run cleanup
    result = cleanup_output_folder(dry_run=args.dry_run)
    
    if args.dry_run:
        print("\n✅ DRY RUN completed! No files were deleted.")
        print("   Run without --dry-run to actually delete files.")
    else:
        print(f"\n✅ Cleanup completed!")
        print(f"   Deleted: {result['deleted_png']} PNG + {result['deleted_json']} JSON")