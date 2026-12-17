# 音盤発掘室・先行研究 第七報 — 盤から資料へ、資料から音楽へ

**最初に作るべきなのは、すべての目録を一度に検索する画面ではなく、「何が見つかったか」「どこで見聞きできるか」「なぜこの音楽につながるか」が分かる資料棚です。** 盤のページから雑誌・公演・放送へ進めて、資料のページからも盤や演奏者へ戻れるようにします。既存の静的サイトでは、まず確認済みの個票を編集して結び、次に利用条件を確認できたAPIだけをビルド時に取り込みます。

以下の**「個票確認」**は、公開ページで資料名や識別子などを確認したものです。各館の検索フォームで同じ語を投入して順位・件数を比較したわけではありません。**「未実行」**は今後の検索・照合課題です。API欄は公式文書の確認であり、認証付きリクエスト、定期取得、音源再生、館内利用は実地検証していません。

## 1. 国内:盤以外に何が見つかるか

| 入口 | 確認した資料と検索の手がかり | 仕様と、音盤発掘室での使い分け |
|---|---|---|
| **国立国会図書館サーチ(NDLサーチ)** | **個票確認。** `ミュージック・マガジン` → [雑誌書誌](https://ndlsearch.ndl.go.jp/books/R100000002-I000000032862)、請求記号 `Z11-439`。`坂本龍一` では [音盤『坂本龍一の音楽〜Early Best Songs』](https://ndlsearch.ndl.go.jp/books/R100000002-I000009026767) と [評伝の特装版](https://ndlsearch.ndl.go.jp/books/R100000002-I032642712) が別の個票。 | [API仕様](https://ndlsearch.ndl.go.jp/help/api/specifications)は検索用にSRU・OpenSearch・OpenURL、収集用にOAI-PMHを区別。[OAI-PMH仕様](https://ndlsearch.ndl.go.jp/help/api/oai_pmh)の `ListRecords` は `metadataPrefix` と `from` が必須、`until` と `set` は任意。書誌ID・請求記号・所蔵は別項目にし、[提供元別の利用条件](https://ndlsearch.ndl.go.jp/help/api)を確認する。雑誌の所蔵、特定号の所蔵、その号の記事索引、本文公開は別々に扱う。 |
| **歴史的音源(れきおん)** | **個票確認。** `東京音頭` から見つけた [「四国音頭(東京音頭替唄)」](https://dl.ndl.go.jp/info:ndljp/pid/1322014) は小唄勝太郎・三島一声、永続的識別子 `info:ndljp/pid/1322014`。個票の公開範囲は「れきおん参加館/国立国会図書館内公開」。 | [公式案内](https://ndlsearch.ndl.go.jp/rnavi/avmaterials/rekion)は、SP盤・金属原盤等のデジタル化資料について、インターネット公開と参加館等での公開を区別する。「替唄」を同一録音にまとめず、関連の種類として表示する。この個票に「今すぐ聴く」は出さない。れきおん専用の取得・再生APIは確認していない。 |
| **CiNii Research** | **個票確認。** `はっぴいえんど/日本語ロック` の調査から、増田聡「日本語ロック論争の問題系――内田裕也と大滝詠一は何において対立したのか」[CRID `1521136280736494976`](https://cir.nii.ac.jp/crid/1521136280736494976) を確認。『ユリイカ』36巻9号、158–168頁。所蔵への導線はあるが、個票から本文公開は確認できなかった。 | [OpenSearch仕様](https://support.nii.ac.jp/ja/cir/r_opensearch)には `q`・`creator`・`title`、RSS・Atom・JSON-LD等があり、仕様上 `appid` が必須。CRIDと、存在する場合のDOI・原提供元IDを別に残す。論文の著者を演奏者にせず、「論じた」と「参加した」を分ける。 |
| **ジャパンサーチ** | **個票確認。** `琵琶` → [琵琶(銘「文殊丸」)](https://jpsearch.go.jp/item/nmj01-H_46_100)。個票に画像利用の条件がある。坂本龍一のジャパンサーチ個票は今回未確認。 | [検索ガイド](https://jpsearch.go.jp/userguide/02)では、種類・時間/時代・利用条件などで絞り込める。[簡易Web API](https://jpsearch.go.jp/static/developer/webapi/ch3_search_api.html)はアイテム横断検索 `/api/item/search/jps-cross` を案内。[NDLラボの解説](https://lab.ndl.go.jp/data_set/tutorial/app_tutorial/)ではWeb APIはJSON、[SPARQL](https://jpsearch.go.jp/rdf/sparql-explain)では人名・年月・場所などを正規化したRDFを利用できる。正規化URIは照合の手がかりにし、元の表記と提供元個票は残す。 |
| **文化遺産オンライン** | **個票確認。** `琵琶` → 京都国立博物館所蔵の [黒漆雲龍螺鈿琵琶](https://online.bunka.go.jp/heritages/detail/535828)。上の「文殊丸」とは別資料。楽器の現物情報は、琵琶の録音や公演とは異なる。 | [e-GovのAPIカタログ](https://api-catalog.e-gov.go.jp/info/ja/apicatalog/view/56)にはREST・XMLの検索APIがあるが、説明上は参加館の登録作品を自館サイト等で検索・閲覧させる用途。第三者による横断収集の条件と稼働は未確認。初版は個票リンクとし、画像を転載しない。 |
| **地域デジタルアーカイブ** | **個票確認。** `宮古島の歌` → 琉球大学の [『宮古島の歌 上』](https://shimuchi.lib.u-ryukyu.ac.jp/collection/iha/ih07801)。これは歌謡集で、資料画像への導線がある。別の [沖縄民謡調査録音データベース](https://www.ken.okigei.ac.jp/odb/about) はカセットの表題・地域名・年代で探せるが、音源・映像・画像は来学申請が必要。 | 「歌詞を読む」「現地録音を調べる」「来学して聴く」を別の入口にする。歌名や島名だけで歌謡集と採録テープを同定しない。資料IDは所蔵機関と組にし、採録地・採録年・歌唱者は出典つきで保持。公開APIや更新頻度は今回確認していない。 |
| **早稲田大学演劇博物館** | **公演告知確認。** `嫗山姥` → [素浄瑠璃「嫗山姥」廓噺の段](https://enpaku.w.waseda.jp/ex/21116)。2025年12月19日、小野記念講堂、豊竹若太夫(浄瑠璃)、鶴澤清介(三味線)ほか。確認したのは告知で、実演や録画の確認ではない。 | [演博のデジタルアーカイブ](https://enpaku.w.waseda.jp/db)はキーワード検索の入口。告知、上演、プログラム、舞台写真、収録映像を別レコードにし、人名は役割つきで結ぶ。確認した案内から公開検索API・IIIFの一律提供は確認できなかった。 |
| **放送ライブラリー** | **個票確認。** `村上春樹/小野リサ` の手がかりになる [『村上RADIO ~今日はすべて日本語の歌詞です~』](https://www.bpcj.or.jp/program/detail/R24690/)、番組ID `R24690`。番組紹介には小野リサ「爪」などの曲目がある。 | [番組検索](https://www.bpcj.or.jp/program/search/)と[視聴FAQ](http://www.bpcj.or.jp/faq)を分けて案内する。曲目は「番組で流れた曲」の根拠であって、盤の版や放送局スタジオでの生演奏の根拠ではない。番組個票がウェブにあっても、番組そのもののオンライン視聴は案内しない。公開APIは未確認。 |
| **音楽専門図書館** | **コレクション確認。** 国立音楽大学附属図書館の [ベートーヴェン初期印刷楽譜コレクション](https://www.lib.kunitachi.ac.jp/shiryo/beethoven/) は初版・後続版・編曲版を見比べる入口。[所蔵検索](https://www.lib.kunitachi.ac.jp/shiryo/)とは用途が異なる。[民音音楽ライブラリー](https://museum.min-on.or.jp/library)は楽譜・録音資料等を所蔵し、来館利用は事前予約が必要。 | **未実行:** ベートーヴェンの同一作品を作品番号・編成・版で比較し、国立音大と民音の所蔵を個票単位で照合する。楽譜の版は録音や盤の版と独立させる。両館について汎用の公開検索API・更新通知は未確認のため、まずOPAC・利用案内への導線とする。 |

## 2. 国際:集約機関、所蔵目録、投稿アーカイブを区別する

| 入口 | 確認した資料と、未実行の検索 | API・出典・権利 |
|---|---|---|
| **Europeana** | **コレクション確認。** [セルビア国立図書館の78回転盤コレクション](https://pro.europeana.eu/index.php/data/digital-collection-of-78-rpm-gramophone-national-library-of-serbia)。**未実行:** ジャンゴ・ラインハルト/「マイナー・スウィング」でEuropeanaの個票を確認し、録音と楽譜を区別する。 | [検索UI](https://www.europeana.eu/en/help/search-tips)はタイトルと全文を分けて探せる。[Search API](https://europeana.atlassian.net/wiki/spaces/EF/pages/2385739812/Search-API)は `query`・`qf` などを提供し、[APIキー](https://www.europeana.eu/en/how-to-register-for-and-manage-an-api-key)が必要。[CC0の対象はメタデータ](https://www.europeana.eu/en/rights/usage-guidelines-for-metadata)であり、音源・画像に一括適用しない。集約側のIDと提供館の個票・権利表示を残す。 |
| **DPLA** | **個票確認。** `sheet music` を手がかりに見つけた [音楽図書館の楽譜・図書展示](https://dp.la/item/fd0c4780dca1238fdb80506703c0dcc4) は、楽譜そのものではなく**映像**。提供元はUNT Libraries Special Collections、連携窓口はThe Portal to Texas History。**未実行:** デューク・エリントン/「A列車で行こう」のDPLA個票照合。 | [API](https://pro.dp.la/developers/requests)は `/v2/items` の `q` で検索し、アイテムIDで詳細を取得。[認証仕様](https://pro.dp.la/developers/api-basics)は `api_key` を要求する。提供館と連携窓口を分け、複製・公開は個票が指す提供元の条件を確認する。結果への語の一致と資料種別の一致は別に評価する。 |
| **Internet Archive** | **個票確認。** [『狂気の日本』WordPress版のアーカイブ](https://archive.org/details/kyoukinonihon-full-archive) は、アイテムID `kyoukinonihon-full-archive`、種別表示は `audio`。個票を確認したが、全ファイルの内容、収録網羅性、再配布許諾は確認していない。 | [Item Metadata API](https://archive.org/developers/md-read.html)は `/metadata/{identifier}` のJSONでアイテム単位の情報を返す。サイト内では投稿アイテム、添付ファイル、元のブログ、盤・録音を別扱いにする。公開されていることを埋め込み・ミラー・再配布の許諾とはみなさない。 |
| **WorldCat** | **参加館側の書誌を確認。** マイルス・デイヴィス『カインド・オブ・ブルー』の [ウィスコンシン大学マディソン校の個票](https://search.library.wisc.edu/catalog/9910411894502121) は50周年記念版、OCLC番号 `ocn275169566`。**未実行:** WorldCat側でこの番号を引き、別版と所蔵館を照合する。 | [一般向け検索ガイド](https://help.oclc.org/Discovery_and_Reference/WorldCat-org/Search/Search_WorldCat_org/10Perform_a_catalog_search)と [Search API](https://www.oclc.org/developer/api/oclc-apis/worldcat-search-api.en.en.html) は別。API 2.0は [OAuth 2.0](https://www.oclc.org/developer/support/worldcat-search-transition.en.html) を使い、公式案内に契約・利用資格の条件がある。一般公開検索を無条件の取得・再配布APIとみなさず、初版は所蔵・版照合のリンクにとどめる。 |

## 3. 地下音楽:公的目録で拾えない資料にも入口を作る

- **盤から入る:** [『Gozira Special Dinner』の再発案内](https://record-day.jp/item/fjsp511)で、LPの品番 `FJSP511`、MIRRORS、MR.KITE、FLESH、MARIA 023、TSUNEMATSU MASATOSHIの収録名義を確認した。再発の個票を初版や各シングルの個票に上書きしない。`Gozira`・`ゴジラ・レコード`・`FJSP511` は別々の検索入口にし、**コンピに収録されたことを共演の証拠にしない**。NDL・WorldCatの所蔵照合は未実行。
- **ミニコミから入る:** [『修羅』Vol.4のYASUインタビュー後編を紹介するページ](https://old-punx.blog.jp/archives/18090518.html)では、1985年10月発行の号が示される。原誌の号、原記事、後年の紹介・翻刻、そのURLを別に記録する。インタビュー題にある名義の並びだけで、改名・在籍時期・出演を確定しない。原誌所蔵と全文転載許諾は未確認。
- **特集から入る:** [『レコード・コレクターズ』2025年4月号の公式目次](http://musicmagazine.jp/rc/rc202504.html)には鈴木茂『バンド・ワゴン』特集がある。目次は「この号が盤を扱った」の根拠になるが、本文の論旨や評者の評価の根拠にはしない。公的所蔵が未確認でも、公開目次は独立した入口にできる。

横断結果のゼロ件表示は、**「この検索範囲で見つからなかった」**とする。「未収録」「現物なし」とは書かない。公的目録、出版社、店舗、個人の記録は、優劣を一律に付けず、**それぞれが何を裏づけるか**を示す。再発告知は再発品番に、公開目次は記事の所在に、現物画像はその画像で読める範囲に使う。

## 4. 転用設計:名寄せ・出典・双方向導線

**三つの単位を分ける。** ①音楽上の対象(人・団体・作品・録音・盤の版・公演・放送)、②資料と出典レコード(楽譜、雑誌号、記事、プログラム、投稿、所蔵個票)、③両者を結ぶ根拠つきの関係。たとえば「雑誌号に記事を掲載」「記事が盤を論じる」「曲を番組で使用」「公演告知で三味線担当と記載」は別の関係です。同じ資料が集約サイトと所蔵館に載る場合は表示をまとめても、双方のレコードは保持します。

- **識別子・異表記:** 自サイトの恒久IDに `提供元+主要ID` を複数ひも付ける。CRID、OCLC番号、NDLの書誌ID・PID、規格品番は、どの種類の対象を指すかを明記する。`坂本龍一/坂本 龍一/Ryuichi Sakamoto` や `MR.KITE/MR. KITE` は検索候補を広げるが、自動統合の根拠にはしない。版は品番・レーベル・媒体・刊行情報、人は典拠・役割・活動情報で照合する。衝突は「同一候補」のまま保留し、採否と根拠を記録する。
- **出典と権利:** 正規化値と原表記を分ける。各関係に原個票URL、提供館、参照箇所、確認日を付け、訂正前の根拠も追えるようにする。`閲覧・視聴条件` と `メタデータ・画像・本文・音声それぞれの再利用条件` は別欄にする。不明は不明のままにし、権利不明の画像や音声は自サイトに載せない。
- **双方向導線:** 盤側に「この盤を扱った記事」、記事側に「この記事が扱う盤」を同じ関係データから生成する。外部個票へのリンクは結果カードから直接開けるようにし、自サイトの資料ページは引用・共有できる恒久URLにする。外部機関からの逆リンクは自動では生まれない。まず訂正・参照に使えるURLを公開し、相互リンクやデータ提供は合意が取れた相手から進める。
- **一般向けの見せ方:** 検索結果は「聴ける音」「読める資料」「見に行ける所蔵」「公演・放送の記録」に分け、何ができるかを文字で示す。名前を知らなくても「同じ曲の替唄」「ある島で採録された歌」「一枚の盤を取り上げた記事」から始められる。検索は一致した語や項目を表示し、寄り道は編集で選んだ少数のリンクから。個人の履歴で並び替えず、戻ったときに絞り込みと位置を復元する。

## 5. 静的サイトへの導入順と検品条件

| 優先 | 実装 | 公開前の合格条件 |
|---|---|---|
| **最優先:編集リンク集を資料棚にする** | 上記の個票例から、既存の人・盤ページに出典カードを追加。資料側の静的ページと逆リンクも作る。来館・要申請・権利不明を文字で出し、外部APIを閲覧時の必須条件にしない。 | JavaScriptなしで資料名・関係の根拠・提供元・原個票リンクを読める。各関係で往復できる。「四国音頭」に自サイトの再生ボタンが出ない。DPLAの展示映像が楽譜扱いにならない。 |
| **次点:国内APIで小さく定期更新** | NDLサーチ、CiNii Research、ジャパンサーチの順に、利用条件を確認した範囲だけ取得し、ビルド時に小さな検索索引を生成する。NDLで収集が許されるデータはOAI-PMHの更新範囲を使い、他の連携先は明示された差分仕様がなければ対象クエリを再取得して比較する。 | `取得日時`、提供元が返す場合の `レコード更新日時`、`参照確認日` を区別。再取得で同一IDが増殖しない。タイムアウトや一時エラーを削除やゼロ件に変えない。提供元の削除・権利変更を確認したら表示を見直す。キャッシュ禁止や掲載停止の指示がある場合は旧版を残さない。 |
| **その後:海外・地域・地下音楽の範囲を広げる** | Europeana・DPLAはキーと条件を確認後、限定した資料群から。Internet Archiveはまず選定済みIDのメタデータ取得に限定。WorldCat、地域資料、演博、放送、専門館は、条件が確認できるまで個票リンクまたは編集した検索案内を主にする。 | 外部障害でも既存ページが読める。APIキーは公開HTMLや検索索引に入らない。『Gozira Special Dinner』の再発と初版、琵琶の別資料、記事と掲載号を誤統合しない。 |

**初回の横断検品は同じ語での件数競争にしない。** `坂本龍一/Ryuichi Sakamoto`、`東京音頭`、`琵琶`、`小野リサ`、`FJSP511`、`修羅 YASU` を使い、検索語・対象サービス・絞り込み・確認日・確認した個票・一致理由・利用条件を記録します。国外ではジャンゴ・ラインハルト、デューク・エリントン、OCLC番号 `ocn275169566` を追試に回します。成功条件は、一件多く集めることではなく、**好きな盤から出発した人が、別種の資料を見つけ、それが何で、どこで読める・聴けるのかを説明できること**です。

## 参照資料
- [国立国会図書館サーチが提供するOAI-PMH | NDLサーチ | 国立国会図書館](https://ndlsearch.ndl.go.jp/help/api/oai_pmh)
- [CiNii ResearchのOpenSearch | 学術コンテンツサービス サポート](https://support.nii.ac.jp/ja/cir/r_opensearch)
- [ジャパンサーチ利用ガイド02「検索機能」 - ジャパンサーチ](https://jpsearch.go.jp/userguide/02)
- [村上ＲＡＤＩＯ　～今日はすべて日本語の歌詞です～ | 放送ライブラリー公式ページ](https://www.bpcj.or.jp/program/detail/R24690/)
- [音楽ライブラリー | 民音音楽博物館](https://museum.min-on.or.jp/library)
- [How to search Europeana | Europeana](https://www.europeana.eu/en/help/search-tips)
- [Search API Documentation - Europeana Knowledge Base - Confluence](https://europeana.atlassian.net/wiki/spaces/EF/pages/2385739812/Search-API)
- [[Exhibition of sheet music and books from the Music Library] | DPLA](https://dp.la/item/fd0c4780dca1238fdb80506703c0dcc4)
- [API Basics | DPLA](https://pro.dp.la/developers/api-basics)
- [(WordPress) 狂気の日本 Full Archive : 狂気の日本 : Free Download, Borrow, and Streaming : Internet Archive](https://archive.org/details/kyoukinonihon-full-archive)
- [レコードの日 オフィシャルサイトオムニバス (MIRRORS, MR.KITE, FLESH, MARIA 023, TSUNEMATSU MASATOSHI) – GOZIRA SPECIAL DINNER | レコードの日 オフィシャルサイト](https://record-day.jp/item/fjsp511)
- [インディーズのミニコミ誌 : ダンボールの中の80年代](https://old-punx.blog.jp/archives/cat_181166.html)
- [レコード・コレクターズ2025年4月号:株式会社ミュージック・マガジン](http://musicmagazine.jp/rc/rc202504.html)

Parallel research ID: resp_5b73571b-5593-44b9-a25a-b11b5d917e99
