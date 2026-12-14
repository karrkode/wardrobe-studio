import logging, shutil, tempfile
from pathlib import Path
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler

def logger(data):
    folder=data/'logs'; folder.mkdir(parents=True,exist_ok=True)
    log=logging.getLogger('wardrobe'); log.setLevel(logging.INFO)
    if not log.handlers: log.addHandler(RotatingFileHandler(folder/'diagnostics.log',maxBytes=1_000_000,backupCount=3))
    log.handlers[0].setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s')); return log

def backup_on_upgrade(data,version):
    marker=data/'version.txt'; previous=marker.read_text().strip() if marker.exists() else '1.0.0'
    if previous==version: return None
    if not (data/'wardrobe.json').exists(): marker.write_text(version); return None
    folder=data/'backups'; folder.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        snapshot=Path(tmp)/'snapshot'; snapshot.mkdir()
        for name in ('wardrobe.json','renders','photos','version.txt'):
            src=data/name
            if src.is_dir(): shutil.copytree(src,snapshot/name)
            elif src.is_file(): shutil.copy2(src,snapshot/name)
        archive=shutil.make_archive(str(folder/f'before-{version}-{stamp}'),'zip',snapshot)
    marker.write_text(version); return archive
