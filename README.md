# Smart Starosta — Python

Windows жүйесінде Python 3.10+ орнатылған болса, Start-Kundelik.cmd файлын ашыңыз.
Басқа жүйеде `python3 app.py --open` командасын орындаңыз.
Мекенжайы http://127.0.0.1:5072/. Серверді тоқтату үшін Ctrl+C басыңыз.
Қосымша pip пакеттері қажет емес. Firebase үшін интернет керек.

- app.py жергілікті HTTP серверін іске қосады.
- client.py браузердегі Brython арқылы аккаунтты, рөлдерді, топ құруды, жергілікті көшірмені және синхрондауды басқарады.
- diary.py қатысу көрсеткіштерін, бөлім есебін және ЖИ статистикасын есептейді. Тест үшін `python -m unittest` орындаңыз.
- journal.py студенттерді, сабақтарды, жазбаларды, қатысу белгілерін, кешігу уақытын және өзгерісті қайтаруды басқарады.
- dashboard.py бөлім есебінің сүзгілерін, кестелерін және қатысу тарихын дайындайды.
- workbooks.py күндік және топтық Excel парақтарын, формулаларын құрады. report-excel.js оларды XLSX файлына жинайды.
- firebase.js Firebase Web SDK-мен байланысады. React экранды көрсетеді. Браузердегі JavaScript модульдері Gemini, DOM, файл жүктеу және PWA қызметтерін байланыстырады.
- Brython 3.15.1 лицензиясы BRYTHON-LICENSE.txt файлында.

## Firebase және жариялау

Бұрынғы mykundelik жобасы, users, reports, staffRoles, departments жолдары және Firestore ережелері сақталды.
Email/Password әдісі мен Firestore қосулы болуы керек. Бөлім рөлдерін жоба иесі тағайындайды.
Firebase SDK және браузерге қажет кітапханалар `web/` қалтасында. Бет үлгісі мен дизайн `assets/` ішінде.

Gemini үшін mykundelik жобасында [Firebase AI Logic](https://firebase.google.com/docs/ai-logic/get-started?platform=web) пен [App Check](https://firebase.google.com/docs/app-check/web/recaptcha-enterprise-provider) баптаңыз.
reCAPTCHA Enterprise домендеріне `dzondzon771-rgb.github.io` қосыңыз. Жария сайт кілтін «AI талдау» → «Баптау» арқылы енгізіңіз немесе `web/ai-assistant.js` файлындағы PUBLIC_APP_CHECK_SITE_KEY өрісіне жазыңыз.
Құпия кілттерді репозиторийге қоспаңыз. Gemini топ атауы мен жинақталған статистиканы алады.

## Бастапқы код және жариялау

Репозиторийдің негізгі тармағы — `python`. Жергілікті сервер бетті Python арқылы жадта құрастырады.
Сайтты жинау үшін `python build.py` орындаңыз. Дайын бет пен оған қажетті файлдар `dist/` қалтасына жазылады.
`python -m unittest` журналды, есептерді және бетке қажет файлдарды тексереді.
Жарияланған нұсқамен салыстыру үшін `git fetch origin main` және `python build.py --verify` орындаңыз.

[Ашық сайт](https://dzondzon771-rgb.github.io/my-kundelik/) GitHub Pages арқылы `main` тармағынан жұмыс істейді.
`python` тармағындағы өзгерістер автоматты түрде жарияланбайды.
Жариялау үшін `dist/` ішіндегі файлдарды `main` тармағының түбіріне көшіріп, тексергеннен кейін коммит жасап, GitHub-қа жіберіңіз.
React интерфейсі, Tailwind стильдері және Brython кітапханалары бастапқы дизайн мен браузердегі Python ортасын сақтайды.
