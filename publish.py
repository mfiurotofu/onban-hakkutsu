"""Build a fresh portable directory. Never uploads, mirrors or replaces a live site."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build import build
from export_catalog import export
from features import pages, write_pages


def bundle(destination):
    if destination.exists():
        raise FileExistsError('既存の出力先には上書きできません')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp)/'public'
        stage.mkdir()
        build(stage/'index.html')
        export(stage/'catalogue.json')
        write_pages(pages(),stage/'pages')
        stage.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    bundle(parser.parse_args().destination)
