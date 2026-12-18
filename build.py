"""Compile the offline app. All external links stay inert until clicked."""
from pathlib import Path
import json
import sys
from publication import catalogue
from features import pages


def catalog(*, bulk=False):
    return dict(catalogue(bulk), features=pages(bulk=bulk))


def build(output):
    html=Path(__file__).with_name('template.html').read_text(encoding='utf8')
    html=html.replace('/*ARCHIVE_STYLE*/',Path(__file__).with_name('archive.css').read_text(encoding='utf8'))
    html=html.replace('/*OUTBOUND_MODULE*/',Path(__file__).with_name('outbound.js').read_text(encoding='utf8'))
    html=html.replace('/*EXPLORATION_MODULE*/',Path(__file__).with_name('exploration.js').read_text(encoding='utf8'))
    html=html.replace('/*ARCHIVE_MODULE*/',Path(__file__).with_name('archive.js').read_text(encoding='utf8'))
    html=html.replace('/*CONCERT_MODULE*/',Path(__file__).with_name('concert.js').read_text(encoding='utf8'))
    html=html.replace('/*TRACK_MODULE*/',Path(__file__).with_name('track.js').read_text(encoding='utf8'))
    html=html.replace('/*RESEARCH_MODULE*/',Path(__file__).with_name('research.js').read_text(encoding='utf8'))
    html=html.replace('/*RECORD_MODULE*/',Path(__file__).with_name('record.js').read_text(encoding='utf8'))
    data=json.dumps(catalog(),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    Path(output).write_text(html.replace('/*DATA*/',data),encoding='utf8')


if __name__=='__main__':
    build(sys.argv[1] if len(sys.argv)>1 else 'index.html')
