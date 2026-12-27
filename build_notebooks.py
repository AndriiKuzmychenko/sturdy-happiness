"""Wykonanie notatników w oddzielnych jądrach Pythona i zapis wyników."""
import asyncio
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent
NOTEBOOKS = ['01_eda.ipynb', '02_split.ipynb', '03_validation.ipynb', '04_test.ipynb']


def main():
    if sys.platform == 'win32' and sys.version_info < (3, 14):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    with TemporaryDirectory() as tmp:
        for name in ['JUPYTER_CONFIG_DIR', 'JUPYTER_DATA_DIR', 'JUPYTER_RUNTIME_DIR',
                     'IPYTHONDIR', 'MPLCONFIGDIR']:
            path = Path(tmp, name)
            path.mkdir()
            os.environ[name] = str(path)
        # Każdy notatnik ma własne importy i nie zależy od pamięci poprzedniego.
        for filename in NOTEBOOKS:
            path = ROOT / filename
            book = nbformat.read(path, as_version=4)
            print('Uruchamianie', filename, flush=True)
            NotebookClient(book, kernel_name='python3', timeout=300,
                           record_timing=False, coalesce_streams=True,
                           resources={'metadata': {'path': str(ROOT)}}).execute()
            nbformat.validate(book)
            nbformat.write(book, path)
            print('OK', filename, flush=True)


if __name__ == '__main__':
    main()
