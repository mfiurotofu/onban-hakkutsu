"""Small editorial LP dossiers. Credits are local to an edition, never artist IDs."""
from datetime import date
from html import escape
from publication import approved_features
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def pages(items=None, bulk=False):
    if items is None:
        items = approved_features(bulk)
    book = {}

    def add(kind, slug, caption, title, text, **extra):
        key = kind + ':' + slug
        if key in book or not re.fullmatch('[a-z0-9-]+', slug):
            raise ValueError('Invalid or duplicate feature ID')
        book[key] = dict(key=key, kind=caption, title=title, text=text, links={}, **extra)
        return key

    def connect(key, heading, target):
        book[key]['links'].setdefault(heading, []).append(target)

    for item in items:
        # A source grants access to its complete assertion, including its credits.
        sources = [s for s in item['sources']
                   if s.get('use') in (('bulk',) if bulk else ('display','bulk'))
                   and not s.get('expires')]
        if not sources:
            continue
        feature = item['feature']
        f = add('feature', feature['id'], '発掘特集', feature['title'], feature['text'],
                date=str(date.fromisoformat(feature['edited'])))
        r = add('edition', item['id'], '再発 LP', item['title'],
                '収録名義は案内の掲載順です。曲順、共演、動画との録音の一致は未確認です。',
                number=item['number'], label=item['label'])
        connect(f, 'この一枚を開く', r)
        credits = {}
        for s in sources:
            if not s['url'].startswith('https://'):
                raise ValueError('Expected HTTPS evidence')
            d = add('document', s['id'], '再発案内', s['title'],
                    s['location']+'。'+s['access'], provider=s['provider'], url=s['url'],
                    date=str(date.fromisoformat(s['checked'])))
            if 'rights' in item:
                book[d]['rights'] = item['rights']
            connect(d, 'ここに載る一枚', r)
            for slug, name in s['artists'].items():
                if slug not in credits:
                    c = add('credit', slug, '収録名義', name,
                            '再発案内に載る表記です。同名の曲や別の演奏者との対応は未確認です。')
                    credits[slug] = c
                    connect(c, 'この名義が入ったコンピ', r)
                    connect(r, '同じコンピに収録', c)
                elif book[credits[slug]]['title'] != name:
                    raise ValueError('Conflicting credit')
                connect(d, '案内に載る名義', credits[slug])
            connect(r, '文献・読み物', d)
        connect(r, '発掘特集', f)
    return book


def filename(key):
    return key.replace(':','-')+'.html'


def write_pages(book, directory):
    # Always use a fresh destination so withdrawn pages cannot survive a rebuild.
    directory.mkdir(parents=True, exist_ok=True)
    if any(directory.iterdir()):
        raise ValueError('静的ページの出力先には空のディレクトリを指定してください')
    css = (ROOT/'archive.css').read_text(encoding='utf8')
    for key, page in book.items():
        title = escape(page['title'])
        text = escape(page['text'])
        body = [f'<small>{escape(page["kind"])}</small><h1>{title}</h1>']
        if 'number' in page:
            body.append(f'<strong>{escape(page["label"])} · {escape(page["number"])}</strong>')
        body.append(f'<p>{text}</p>')
        if 'date' in page:
            body.append('<small>編集・照合 '+page['date']+'</small>')
        for heading, targets in page['links'].items():
            body.append(f'<section><h2>{escape(heading)}</h2>')
            for target in targets:
                dest = book[target]
                caption = ' · '.join(filter(None,[dest['title'],dest.get('number'),dest.get('provider')]))
                body.append(f'<a href="{filename(target)}">{escape(caption)} →</a>')
            body.append('</section>')
        if 'rights' in page:
            body.append('<small>'+escape(page['rights']['attribution']+' · '+page['rights']['license'])+'</small>')
        if 'url' in page:
            body.append(f'<a rel="noreferrer" href="{escape(page["url"])}">{escape(page["provider"])} · 原個票 ↗</a>')
        html = f'''<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} ｜ {page["kind"]} ｜ 音盤発掘室</title>
<meta name="description" content="{text}"><style>{css}</style>
<body><main class="folio"><div class="mast">音盤発掘室</div>{"".join(body)}</main></body></html>'''
        (directory/filename(key)).write_text(html, encoding='utf8')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    write_pages(pages(), parser.parse_args().directory)
