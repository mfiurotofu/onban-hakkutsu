import tempfile
from pathlib import Path

from jobledger import Ledger, append_rows, proposal_id


def test_partial_is_not_done():
    with tempfile.TemporaryDirectory() as d:
        led = Ledger(Path(d) / 'ledger.csv')
        led.record('web_collect', 'page', 'u1', 'soundcloud', 'n',
                   'partial', 'cap', '2026-12-17T00:00:00+0900')
        led.record('web_collect', 'page', 'u2', 'soundcloud', 'n',
                   'candidates', '', '2026-12-17T00:00:00+0900')
        led.record('web_collect', 'page', 'u3', 'soundcloud', 'n',
                   'none', '', '2026-12-17T00:00:00+0900')
        done = led.done('web_collect', 'soundcloud')
        assert ('page', 'u1') not in done  # partial retries on resume
        assert ('page', 'u2') in done
        assert ('page', 'u3') in done
    print('jobledger tests OK')


if __name__ == '__main__':
    test_partial_is_not_done()
