import unittest

import classify_videos as cv


class ClassifyTests(unittest.TestCase):
    def verdict(self, title, duration=''):
        return cv.classify(title, duration)

    def test_stream_archive_is_exclude_candidate(self):
        v, r = self.verdict('ライブ配信 アーカイブ', 7200)
        self.assertEqual(v, 'exclude_candidate')
        self.assertTrue(any(x.startswith('stream:') for x in r))

    def test_plain_live_concert_is_music(self):
        v, _ = self.verdict('8½ – LIVE 1985-1987', 3000)
        self.assertEqual(v, 'keep')
        v, _ = self.verdict('某バンド ライブ音源 1982', 2400)
        self.assertEqual(v, 'keep')

    def test_dj_always_kept_even_streamed(self):
        v, r = self.verdict('DJ Old Rat — live stream set', 5400)
        self.assertEqual(v, 'keep')
        self.assertEqual(r, ['dj'])
        v, _ = self.verdict(
            '[1993] Takeharu Kunimoto – Special Back-Track For D.J. '
            '(House/New Jack Swing) [Full Remix EP]', 2303)
        self.assertEqual(v, 'keep')

    def test_interview_is_document_game_commentary_excluded(self):
        # Interviews and documentaries stay as reference material
        # (review P1, 2026-12-17); game commentary is still excluded.
        self.assertEqual(self.verdict('作曲家インタビュー')[0], 'document')
        self.assertEqual(self.verdict('某楽団のドキュメンタリー')[0],
                         'document')
        self.assertEqual(self.verdict('レトロゲーム実況 その3')[0],
                         'exclude_candidate')

    def test_dj_substring_is_not_a_dj(self):
        # 'dj' inside another word (adjust) must not trigger the DJ rule.
        self.assertEqual(self.verdict('Adjust Radio live stream', 3600)[0],
                         'exclude_candidate')
        self.assertEqual(self.verdict('或る名義 DJセット', 1800)[0], 'keep')

    def test_stream_hyphen_alone_is_not_document(self):
        # A hyphen is not evidence of music; streamed-music needs
        # music words or feat. (review P1, 2026-12-17).
        self.assertEqual(self.verdict('或る店 - ライブ配信', 3600)[0],
                         'exclude_candidate')

    def test_talk_words_are_review_not_exclude(self):
        self.assertEqual(self.verdict('深夜の雑談と音楽')[0], 'review')
        self.assertEqual(self.verdict('某ポッドキャスト 第12回')[0], 'review')

    def test_duration_only_is_review(self):
        self.assertEqual(self.verdict('無題の音源', 5 * 3600)[0], 'review')
        self.assertEqual(self.verdict('Full Album 10 hours', 10 * 3600)[0], 'keep')
        self.assertEqual(self.verdict('断片', 12)[0], 'review')

    def test_normal_track_is_keep(self):
        self.assertEqual(self.verdict('或る名義 – 或る曲 [1987]', 213)[0], 'keep')

    def test_trailers_are_documents(self):
        self.assertEqual(
            self.verdict('Trailer for a Trio Sonata op.63')[0], 'document')
        self.assertEqual(self.verdict('新作の予告編')[0], 'document')

    def test_streamed_music_is_document_plain_stream_is_not(self):
        v, r = self.verdict(
            'Label || Sean Khan - Palmares Fantasy (feat. Hermeto '
            'Pascoal) Live Stream', 1800)
        self.assertEqual(v, 'document')
        self.assertIn('streamed-music', r)
        self.assertEqual(self.verdict('或る店 のライブ配信', 3600)[0],
                         'exclude_candidate')


if __name__ == '__main__':
    unittest.main()
