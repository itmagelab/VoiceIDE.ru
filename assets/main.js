/* VoiceIDE landing: переключатель RU/EN, появление блоков, копирование команд. */

const VERSION = window.VOICEIDE_VERSION || '';

function withVersion(value) {
  return typeof value === 'string' ? value.replaceAll('{version}', VERSION) : value;
}

const I18N = {
  ru: {
    'doc.title': 'VoiceIDE — код и книги голосом с телефона',
    'doc.description': 'VoiceIDE — приложение для кода и книг голосом: опишите задачу или главу, проверьте изменения и отправьте в GitHub только то, что одобрили.',
    'a11y.skip': 'К основному содержимому',
    'a11y.lang': 'Язык сайта',
    'a11y.sections': 'Разделы',
    'a11y.project': 'Проект',
    'a11y.terminal': 'Пример работы в терминале',
    'a11y.copy': 'Копировать',
    'a11y.copied': 'Скопировано',
    'a11y.toTop': 'Наверх',
    'gh.ribbon': 'Проект на GitHub',
    'gh.label': 'VoiceIDE',
    'brand.tag': 'Код и книги голосом',
    'nav.how': 'Как это работает',
    'nav.features': 'Возможности',
    'nav.screens': 'Скриншоты',
    'nav.install': 'Запуск',
    'nav.faq': 'Вопросы',
    'nav.contacts': 'Контакты',
    'cta.get': 'Как подключить',
    'hero.badge': 'Голосом — код, правки, книги',
    'hero.title.a': 'Пишите код и книги голосом',
    'hero.title.b': '— прямо с телефона.',
    'hero.lead': 'VoiceIDE помогает писать код и книги голосом, показывает, что изменилось, и ничего не отправляет без вашего согласия.',
    'hero.cta.primary': 'Скачать APK',
    'hero.cta.secondary': 'Смотреть скриншоты',
    'hero.download': 'APK · версия v{version} · Android 8.0+ · arm64-v8a',
    'hero.fact1': 'офлайн-диктовка',
    'hero.fact2': 'контроль изменений',
    'alt.tasks': 'Список чатов: код и книги',
    'alt.newTask': 'Новый чат: описание задачи и выбор проекта',
    'alt.chat': 'Чат с агентом: результат работы и проверка изменений',
    'alt.review': 'Проверка изменений по файлам',
    'alt.pr': 'Открытый pull request',
    'how.kicker': 'Простой сценарий',
    'how.title': 'Пять шагов от идеи до готового PR',
    'how.lead': 'ИИ-агент пишет код в изолированном окружении. Изменения отправляются только по вашей команде.',
    'how.s1.title': 'Подключите репозиторий',
    'how.s1.text': 'Войдите через GitHub и выберите проект.',
    'how.s2.title': 'Опишите задачу',
    'how.s2.text': 'Надиктуйте или напишите задачу. Выберите план или сразу сборку. Для книги выберите Book в меню + New.',
    'how.s3.title': 'Следите за ходом работы',
    'how.s3.text': 'Следите за статусом и файлами, с которыми работает агент.',
    'how.s4.title': 'Проверьте изменения',
    'how.s4.text': 'Примите правки, попросите доработать или оставьте замечание.',
    'how.s5.title': 'Создайте PR',
    'how.s5.text': 'Подтвердите отправку — приложение создаст ветку и pull request.',
    'how.note': 'Можно сначала обсудить план, а потом запустить написание кода в один клик.',
    'features.kicker': 'Возможности',
    'features.title': 'Что умеет VoiceIDE',
    'features.lead': 'Простые вещи, которые помогают работать с кодом и книгой прямо с телефона.',
    'features.1.title': 'Удобная диктовка',
    'features.1.text': 'Говорите вместо печати. Текст можно поправить перед отправкой.',
    'features.2.title': 'Работает без интернета',
    'features.2.text': 'Голос распознаётся прямо на телефоне. Аудио никуда не отправляется.',
    'features.3.title': 'План и сборка',
    'features.3.text': 'Сначала обсудите план с ИИ, а потом запустите изменения.',
    'features.4.title': 'Модель и ветка',
    'features.4.text': 'Выберите ИИ-модель и ветку проекта под задачу.',
    'features.5.title': 'Видно каждый шаг',
    'features.5.text': 'Следите за работой агента и файлами, которые он меняет.',
    'features.6.title': 'Удобная проверка',
    'features.6.text': 'Принимайте изменения по файлам, просите доработать или пишите замечание.',
    'features.7.title': 'Книги и статьи',
    'features.7.text': 'Наговаривайте заметки, собирайте главы и правьте книгу вместе с ИИ.',
    'features.8.title': 'Всё под контролем',
    'features.8.text': 'Изменения и правки книги применяются только после вашего подтверждения.',
    'screens.kicker': 'Интерфейс',
    'screens.title': 'Как это выглядит на телефоне',
    'screens.lead': 'Экраны приложения: чаты, ревью, публикация и работа над книгой.',
    'screens.1.text': 'Список чатов: обычные чаты и книги.',
    'screens.2.text': 'Новый чат: опишите задачу и выберите проект.',
    'screens.3.text': 'Чат с агентом: результат, коммит и проверка.',
    'screens.4.text': 'Проверка изменений по файлам.',
    'screens.5.text': 'Открытый pull request и продолжение работы.',
    'install.kicker': 'Запуск',
    'install.title': 'Скачайте APK и выберите сервер',
    'install.lead': 'Установите приложение на телефон, запросите токены для публичного демо-сервера у автора или запустите свой сервер.',
    'download.label': 'Приложение для Android',
    'download.title': 'Скачайте VoiceIDE',
    'download.text': 'APK-файл для Android 8.0 и новее с процессором arm64-v8a. Установите его на телефон и откройте приложение.',
    'download.cta': 'Скачать APK',
    'download.releases': 'Все версии на GitHub',
    'download.fact.version': 'Версия',
    'download.fact.android': 'Система',
    'download.fact.abi': 'Процессор',
    'download.fact.format': 'Формат',
    'install.a.title': 'Публичный демо-сервер',
    'install.a.text': 'Доступ к демо-серверу открывается по токенам. Запросите токены у автора, чтобы попробовать приложение без настройки собственного сервера.',
    'install.a.hint': 'Напишите в Телеграм или на почту — автор выдаст токены и подскажет, как указать их в приложении.',
    'install.a.cta': 'Запросить токены',
    'install.b.title': 'Свой сервер',
    'install.b.text': 'Вы можете развернуть серверную часть на своем оборудовании одной Docker-командой. Потребуется свой домен и открытые порты.',
    'install.b.hint': 'Локальный сервер доступен на порту 8080, а для внешних подключений автоматически настраивается безопасное соединение.',
    'install.code.comment': '# настройки и ключи',
    'install.req.title': 'Что нужно для старта',
    'install.req.android': 'Смартфон на Android',
    'install.req.abi': 'Современный процессор',
    'install.req.github': 'Аккаунт GitHub',
    'install.req.llm': 'Ключ к ИИ-провайдеру',
    'install.req.1': 'версии 8.0 или новее с микрофоном.',
    'install.req.2': '— поддерживается большинство современных устройств.',
    'install.req.3': '— для подключения ваших проектов.',
    'install.req.demo': 'Токены демо-сервера',
    'install.req.5': '— запросите у автора, если пользуетесь публичным демо.',
    'install.req.4': '— если вы запускаете собственный сервер.',
    'privacy.kicker': 'Безопасность',
    'privacy.title': 'Конфиденциальность по умолчанию',
    'privacy.1.title': 'Защита данных',
    'privacy.1.text': 'Ключи доступа зашифрованы. При отключении аккаунта данные удаляются.',
    'privacy.2.title': 'Ваш голос не пишется',
    'privacy.2.text': 'Аудио не хранится и не отправляется. Распознавание идёт на телефоне.',
    'privacy.3.title': 'Полный контроль',
    'privacy.3.text': 'ИИ работает в изолированном окружении. Без вашего подтверждения ничего не меняется.',
    'privacy.4.title': 'Защита от утечек',
    'privacy.4.text': 'Пароли и ключи скрываются в логах, история запросов остаётся конфиденциальной.',
    'privacy.5.title': 'Безопасная песочница',
    'privacy.5.text': 'Агент может выполнять только безопасные команды, проект защищён.',
    'privacy.6.title': 'Ваш аккаунт',
    'privacy.6.text': 'Коммиты, ветки и pull request создаются под вашим GitHub и только в выбранном проекте.',
    'faq.kicker': 'Частые вопросы',
    'faq.title': 'Частые вопросы и ответы',
    'faq.lead': 'Коротко о стоимости, доступе к демо-серверу, устройствах, приватности и работе с книгой.',
    'faq.1.q': 'Сколько стоит VoiceIDE?',
    'faq.1.a': 'Приложение бесплатное: APK можно скачать на сайте. Для публичного демо-сервера запросите токены у автора, а для своего сервера понадобятся ключ ИИ-провайдера и аккаунт GitHub.',
    'faq.2.q': 'Какие телефоны поддерживаются?',
    'faq.2.a': 'Android 8.0 или новее. Подойдёт почти любой современный смартфон с микрофоном.',
    'faq.3.q': 'Можно ли диктовать без интернета?',
    'faq.3.a': 'Да. Скачайте голосовую модель один раз — дальше распознавание работает без интернета. Сеть нужна только для ИИ и GitHub.',
    'faq.4.q': 'Может ли ИИ изменить код без моего ведома?',
    'faq.4.a': 'Нет. Агент работает в изолированном окружении, а коммит, ветка и pull request создаются только после вашего подтверждения.',
    'faq.5.q': 'Что нужно для своего сервера?',
    'faq.5.a': 'Свой домен, открытые порты и Docker или Podman. Установка занимает одну команду, HTTPS настраивается автоматически.',
    'faq.6.q': 'Как скачать и установить приложение?',
    'faq.6.a': 'Скачайте APK кнопкой на главной или в разделе «Запуск», установите на Android 8.0 и новее и откройте приложение. Если нужна помощь — контакты в разделе «Контакты».',
    'contacts.kicker': 'Связь',
    'contacts.title': 'Контакты',
    'contacts.lead': 'Вопросы по установке, настройке сервера и поддержке — пишите напрямую: в Телеграм, на почту или позвоните.',
    'contacts.tg.label': 'Телеграм',
    'contacts.tg.value': '@iTmagelab',
    'contacts.tg.hint': 'Самый быстрый способ связи — напишите в Телеграм.',
    'contacts.email.label': 'Почта',
    'contacts.email.value': 'i@itmage.ru',
    'contacts.email.hint': 'Для подробных писем, счетов и документов.',
    'contacts.phone.label': 'Телефон',
    'contacts.phone.value': '+7 993 770-70-71',
    'contacts.phone.hint': 'Звонок или сообщение по этому номеру.',
    'og.image.alt': 'VoiceIDE: список чатов, новый чат, чат с агентом, проверка кода, открытый pull request и книга на экране смартфона',
    'cta.title': 'Опишите задачу или главу голосом',
    'cta.text': 'VoiceIDE напишет код, поможет собрать книгу и покажет изменения. Вы решаете, что отправить.',
    'cta.primary': 'Как подключить',
    'cta.secondary': 'Репозиторий на GitHub',
    'cta.note': 'Скачайте APK, запросите токены для демо-сервера у автора или запустите свой.',
    'footer.tag': 'Код и книги голосом с телефона',
    'footer.copy': 'Код и книги голосом: от идеи до результата.',
    'footer.col1': 'Разделы',
    'footer.col2': 'Проект',
    'footer.repo': 'Репозиторий',
    'footer.made': 'Сделано с помощью VoiceIDE',
    'nav.writing': 'Книги',
    'hero.fact4': 'книги и статьи',
    'alt.newMenu': 'Меню + New: чат или книга',
    'alt.newBook': 'Новая книга: выбор проекта, ветки и модели',
    'alt.writing': 'Писательский чат: помощник предлагает структуру книги',
    'alt.book': 'Оглавление книги',
    'alt.chapter': 'Глава книги: чтение и правка',
    'writing.kicker': 'Книги и статьи',
    'writing.title': 'Книга голосом: от заметки до главы',
    'writing.lead': 'Наговаривайте мысли, а VoiceIDE сохранит их в проект, поможет с оглавлением и предложит правки. Вы подтверждаете каждое изменение.',
    'writing.1.title': 'Создайте книгу',
    'writing.1.text': 'Выберите проект и ветку. Книга или статья будет храниться в вашем репозитории в Markdown.',
    'writing.2.title': 'Наговаривайте заметки',
    'writing.2.text': 'Нажмите New note и говорите. Текст сохранится в проект и попадёт в поток заметок.',
    'writing.3.title': 'Собирайте главы',
    'writing.3.text': 'Откройте книгу, читайте и правьте главы или попросите ИИ предложить структуру и текст.',
    'writing.4.title': 'Всё под вашим контролем',
    'writing.4.text': 'ИИ показывает правки карточкой. Примените их, только если согласны.',
    'screens.6.text': 'Меню + New: чат или книга.',
    'screens.7.text': 'Новая книга: проект, ветка и модель.',
    'screens.8.text': 'Помощник предлагает структуру книги.',
    'screens.9.text': 'Оглавление книги из вашей ветки.',
    'screens.10.text': 'Глава книги: читайте, правьте или спросите ИИ.',
    'faq.7.q': 'Можно ли писать книги и статьи?',
    'faq.7.a': 'Да. В меню + New выберите Book — книга будет храниться в вашем репозитории. Наговаривайте заметки, собирайте их в главы и просите ИИ помочь с правками: ничего не меняется без вашего подтверждения.',
    'faq.8.q': 'Что ещё умеет VoiceIDE?',
    'faq.8.a': 'Управлять приложением голосом в чате команд, присылать уведомления о готовых планах и изменениях, подключать навыки для агента и выбирать ветку проекта.',
    'faq.9.q': 'Как получить доступ к публичному демо-серверу?',
    'faq.9.a': 'Доступ к публичному демо-серверу выдаётся по токенам. Запросите токены у автора: напишите в Телеграм @iTmagelab или на почту i@itmage.ru, затем укажите их в приложении.'
  },

  en: {
    'doc.title': 'VoiceIDE — code and books by voice from your phone',
    'doc.description': 'VoiceIDE is an app for coding and writing books by voice: describe a task or a chapter, review changes, and send only what you approve to GitHub.',
    'a11y.skip': 'Skip to main content',
    'a11y.lang': 'Site language',
    'a11y.sections': 'Sections',
    'a11y.project': 'Project',
    'a11y.terminal': 'Example of work in the terminal',
    'a11y.copy': 'Copy',
    'a11y.copied': 'Copied',
    'a11y.toTop': 'Back to top',
    'gh.ribbon': 'Project on GitHub',
    'gh.label': 'VoiceIDE',
    'brand.tag': 'Code and books by voice',
    'nav.how': 'How it works',
    'nav.features': 'Features',
    'nav.screens': 'Screens',
    'nav.install': 'Get started',
    'nav.faq': 'FAQ',
    'nav.contacts': 'Contacts',
    'cta.get': 'Get started',
    'hero.badge': 'Voice-first code, edits, and books',
    'hero.title.a': 'Write code and books by voice',
    'hero.title.b': '— from your phone.',
    'hero.lead': 'VoiceIDE helps you write code and books by voice, shows what changed, and sends nothing without your approval.',
    'hero.cta.primary': 'Download APK',
    'hero.cta.secondary': 'See screenshots',
    'hero.download': 'APK · version v{version} · Android 8.0+ · arm64-v8a',
    'hero.fact1': 'offline dictation',
    'hero.fact2': 'control over changes',
    'alt.tasks': 'Chat list: code and books',
    'alt.newTask': 'New chat: task description and project selection',
    'alt.chat': 'Agent chat: result and review',
    'alt.review': 'Reviewing changes file by file',
    'alt.pr': 'An open pull request',
    'how.kicker': 'Simple workflow',
    'how.title': 'Five steps from idea to pull request',
    'how.lead': 'The AI agent writes code in an isolated environment. Changes are sent only when you say so.',
    'how.s1.title': 'Connect your project',
    'how.s1.text': 'Sign in with GitHub and pick a project.',
    'how.s2.title': 'Describe the task',
    'how.s2.text': 'Dictate or type a task. Choose plan or build. For a book, pick Book in the + New menu.',
    'how.s3.title': 'Follow the progress',
    'how.s3.text': 'Follow the status and the files the agent is working on.',
    'how.s4.title': 'Review the changes',
    'how.s4.text': 'Accept changes, ask for a rework, or leave a comment.',
    'how.s5.title': 'Create the PR',
    'how.s5.text': 'Confirm sending — the app creates a branch and a pull request.',
    'how.note': 'You can discuss the plan first, then start writing code with one tap.',
    'features.kicker': 'Features',
    'features.title': 'What VoiceIDE can do',
    'features.lead': 'Simple tools that help you work on code and a book right from your phone.',
    'features.1.title': 'Easy dictation',
    'features.1.text': 'Speak instead of typing. Edit the text before sending.',
    'features.2.title': 'Works offline',
    'features.2.text': 'Voice is recognised right on your phone. Audio is never uploaded.',
    'features.3.title': 'Plan and build',
    'features.3.text': 'Discuss a plan with the AI first, then start the changes.',
    'features.4.title': 'Model and branch',
    'features.4.text': 'Pick an AI model and a project branch for the task.',
    'features.5.title': 'See every step',
    'features.5.text': 'Follow what the agent is doing and which files it changes.',
    'features.6.title': 'Easy review',
    'features.6.text': 'Accept changes file by file, ask for a rework, or leave a comment.',
    'features.7.title': 'Books and articles',
    'features.7.text': 'Dictate notes, shape chapters, and edit your book with the AI.',
    'features.8.title': 'Stay in control',
    'features.8.text': 'Changes and book edits apply only after you confirm.',
    'screens.kicker': 'Interface',
    'screens.title': 'What it looks like on a phone',
    'screens.lead': 'App screens: chats, review, publishing, and working on a book.',
    'screens.1.text': 'Chat list: regular chats and books.',
    'screens.2.text': 'New chat: describe a task and pick a project.',
    'screens.3.text': 'Agent chat: result, commit, and review.',
    'screens.4.text': 'Reviewing changes file by file.',
    'screens.5.text': 'An open pull request and the chat to continue.',
    'install.kicker': 'Get started',
    'install.title': 'Download the APK and pick a server',
    'install.lead': 'Install the app on your phone, request tokens for the public demo server from the author, or run your own server.',
    'download.label': 'Android app',
    'download.title': 'Download VoiceIDE',
    'download.text': 'APK file for Android 8.0 or newer with an arm64-v8a processor. Install it on your phone and open the app.',
    'download.cta': 'Download APK',
    'download.releases': 'All versions on GitHub',
    'download.fact.version': 'Version',
    'download.fact.android': 'System',
    'download.fact.abi': 'Processor',
    'download.fact.format': 'Format',
    'install.a.title': 'Public demo server',
    'install.a.text': 'The demo server is available by tokens. Request tokens from the author to try the app without setting up your own server.',
    'install.a.hint': 'Message in Telegram or email — the author will issue tokens and explain how to enter them in the app.',
    'install.a.cta': 'Request tokens',
    'install.b.title': 'Your own server',
    'install.b.text': 'You can deploy the server side on your own hardware with a single Docker command. You will need your own domain and open ports.',
    'install.b.hint': 'The local server runs on port 8080, and a secure connection is set up automatically for external access.',
    'install.code.comment': '# settings and keys',
    'install.req.title': 'What you need to start',
    'install.req.android': 'An Android phone',
    'install.req.abi': 'A modern processor',
    'install.req.github': 'A GitHub account',
    'install.req.llm': 'An AI provider key',
    'install.req.1': 'version 8.0 or newer with a microphone.',
    'install.req.2': '— most modern devices are supported.',
    'install.req.3': '— to connect your projects.',
    'install.req.demo': 'Demo server tokens',
    'install.req.5': '— request them from the author if you use the public demo.',
    'install.req.4': '— if you run your own server.',
    'privacy.kicker': 'Security',
    'privacy.title': 'Private by default',
    'privacy.1.title': 'Data protection',
    'privacy.1.text': 'Access keys are encrypted. When you disconnect your account, your data is deleted.',
    'privacy.2.title': 'Your voice is never recorded',
    'privacy.2.text': 'Audio is never stored or uploaded. Recognition runs on your phone.',
    'privacy.3.title': 'Full control',
    'privacy.3.text': 'The AI works in an isolated environment. Nothing changes without your confirmation.',
    'privacy.4.title': 'Protection from leaks',
    'privacy.4.text': 'Passwords and keys are hidden in the logs, and your request history stays private.',
    'privacy.5.title': 'Safe sandbox',
    'privacy.5.text': 'The agent can only run safe commands, so your project stays protected.',
    'privacy.6.title': 'Your account',
    'privacy.6.text': 'Commits, branches, and pull requests are created under your GitHub account and only in the chosen project.',
    'faq.kicker': 'FAQ',
    'faq.title': 'Frequently asked questions',
    'faq.lead': 'The short answers about pricing, demo access, devices, privacy, and writing books.',
    'faq.1.q': 'How much does VoiceIDE cost?',
    'faq.1.a': 'The app is free: download the APK on this site. For the public demo server, request tokens from the author; for your own server, you need an AI provider key and a GitHub account.',
    'faq.2.q': 'Which phones are supported?',
    'faq.2.a': 'Android 8.0 or newer. Almost any modern phone with a microphone will work.',
    'faq.3.q': 'Can I dictate without the internet?',
    'faq.3.a': 'Yes. Download the voice model once, and recognition works offline after that. You only need the internet for the AI and GitHub.',
    'faq.4.q': 'Can the AI change my code without asking?',
    'faq.4.a': 'No. The agent works in an isolated environment, and commits, branches, and pull requests are created only after you confirm.',
    'faq.5.q': 'What do I need for my own server?',
    'faq.5.a': 'Your own domain, open ports, and Docker or Podman. Installation takes one command, and HTTPS is set up automatically.',
    'faq.6.q': 'How do I download and install the app?',
    'faq.6.a': 'Download the APK from the button on the main page or in the Get started section, install it on Android 8.0 or newer, and open the app. If you need help, see the Contacts section.',
    'contacts.kicker': 'Get in touch',
    'contacts.title': 'Contacts',
    'contacts.lead': 'Questions about installation, setting up the server, or support — write on Telegram, email us, or call.',
    'contacts.tg.label': 'Telegram',
    'contacts.tg.value': '@iTmagelab',
    'contacts.tg.hint': 'The fastest way to get an answer — write on Telegram.',
    'contacts.email.label': 'Email',
    'contacts.email.value': 'i@itmage.ru',
    'contacts.email.hint': 'Best for longer messages, invoices, and documents.',
    'contacts.phone.label': 'Phone',
    'contacts.phone.value': '+7 993 770-70-71',
    'contacts.phone.hint': 'Call or send a message to this number.',
    'og.image.alt': 'VoiceIDE: chat list, new chat, agent chat, code review, an open pull request, and a book on a phone screen',
    'cta.title': 'Describe a task or a chapter by voice',
    'cta.text': 'VoiceIDE writes the code, helps shape your book, and shows what changed. You decide what to send.',
    'cta.primary': 'Get started',
    'cta.secondary': 'Repository on GitHub',
    'cta.note': 'Download the APK, request demo server tokens from the author, or run your own.',
    'footer.tag': 'Code and books by voice from your phone',
    'footer.copy': 'Code and books by voice: from idea to result.',
    'footer.col1': 'Sections',
    'footer.col2': 'Project',
    'footer.repo': 'Repository',
    'footer.made': 'Built with VoiceIDE',
    'nav.writing': 'Books',
    'hero.fact4': 'books and articles',
    'alt.newMenu': 'The + New menu: chat or book',
    'alt.newBook': 'New book: choosing a project, branch, and model',
    'alt.writing': 'Writing chat with an AI-proposed book structure',
    'alt.book': 'The book table of contents',
    'alt.chapter': 'A book chapter: reading and editing',
    'writing.kicker': 'Books & articles',
    'writing.title': 'A book by voice: from note to chapter',
    'writing.lead': 'Dictate your thoughts and VoiceIDE keeps them in your project, helps build the table of contents, and suggests edits. You confirm every change.',
    'writing.1.title': 'Start a book',
    'writing.1.text': 'Choose a project and a branch. Your book or article is stored as Markdown in your repository.',
    'writing.2.title': 'Dictate notes',
    'writing.2.text': 'Tap New note and start talking. The text is saved to your project and added to the notes stream.',
    'writing.3.title': 'Shape the chapters',
    'writing.3.text': 'Open the book, read and edit chapters, or ask the AI to suggest structure and text.',
    'writing.4.title': 'Stay in control',
    'writing.4.text': 'The AI shows edits as a card. Apply them only if you agree.',
    'screens.6.text': 'The + New menu: chat or book.',
    'screens.7.text': 'New book: project, branch, and model.',
    'screens.8.text': 'The assistant proposes a book structure.',
    'screens.9.text': 'The book table of contents from your branch.',
    'screens.10.text': 'A chapter: read, edit, or ask AI.',
    'faq.7.q': 'Can I write books and articles?',
    'faq.7.a': 'Yes. Pick Book in the + New menu — your book is stored in your repository. Dictate notes, shape them into chapters, and ask the AI for edits: nothing changes without your confirmation.',
    'faq.8.q': 'What else can VoiceIDE do?',
    'faq.8.a': 'Control the app by voice in the command chat, get notifications about plans and changes, add skills for the agent, and pick a project branch.',
    'faq.9.q': 'How do I get access to the public demo server?',
    'faq.9.a': 'Access to the public demo server is granted by tokens. Request tokens from the author: message @iTmagelab on Telegram or email i@itmage.ru, then enter them in the app.'
  }
};

const STORAGE_KEY = 'voiceide-lang';
const DEFAULT_LANG = 'ru';

function initialLang() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === 'ru' || saved === 'en') return saved;
  } catch (err) {
    /* приватный режим — просто используем язык по умолчанию */
  }
  const nav = (navigator.language || '').toLowerCase();
  return nav && !nav.startsWith('ru') ? 'en' : DEFAULT_LANG;
}

/* --- версия из assets/version.js --- */

function applyVersion() {
  if (!VERSION) return;

  document.querySelectorAll('[data-version]').forEach((el) => {
    el.textContent = VERSION;
  });

  const ld = document.querySelector('script[type="application/ld+json"]');
  if (!ld) return;
  try {
    const data = JSON.parse(ld.textContent);
    const walk = (node) => {
      if (!node || typeof node !== 'object') return;
      if (Array.isArray(node)) {
        node.forEach(walk);
        return;
      }
      if (node['@type'] === 'SoftwareApplication') node.softwareVersion = VERSION;
      Object.values(node).forEach(walk);
    };
    walk(data);
    ld.textContent = JSON.stringify(data, null, 2);
  } catch (err) {
    /* некорректный JSON-LD не должен ломать страницу */
  }
}

function applyLang(lang) {
  const dict = I18N[lang] || I18N[DEFAULT_LANG];
  const root = document.documentElement;

  root.setAttribute('lang', lang);

  document.querySelectorAll('[data-i18n]').forEach((el) => {
    const value = dict[el.dataset.i18n];
    if (value !== undefined) el.textContent = withVersion(value);
  });

  document.querySelectorAll('[data-i18n-alt]').forEach((el) => {
    const value = dict[el.dataset.i18nAlt];
    if (value !== undefined) el.alt = value;
  });

  document.querySelectorAll('[data-i18n-attr]').forEach((el) => {
    el.dataset.i18nAttr.split(',').forEach((pair) => {
      const [attr, key] = pair.split(':').map((part) => part.trim());
      const value = dict[key];
      if (attr && value !== undefined) el.setAttribute(attr, value);
    });
  });

  /* content-атрибуты метатегов (og:image:alt, twitter:image:alt) */
  document.querySelectorAll('[data-i18n-content]').forEach((el) => {
    const value = dict[el.dataset.i18nContent];
    if (value !== undefined) el.setAttribute('content', value);
  });

  /* заголовок и описания: вкладка браузера, поиск, соцсети */
  document.title = dict['doc.title'];

  const metaMap = [
    ['meta[name="description"]', 'doc.description'],
    ['meta[property="og:title"]', 'doc.title'],
    ['meta[property="og:description"]', 'doc.description'],
    ['meta[name="twitter:title"]', 'doc.title'],
    ['meta[name="twitter:description"]', 'doc.description']
  ];

  metaMap.forEach(([selector, key]) => {
    const value = dict[key];
    if (value === undefined) return;
    document.querySelectorAll(selector).forEach((meta) => meta.setAttribute('content', value));
  });

  document.querySelectorAll('[data-lang-set]').forEach((btn) => {
    btn.setAttribute('aria-pressed', String(btn.dataset.langSet === lang));
  });

  try {
    localStorage.setItem(STORAGE_KEY, lang);
  } catch (err) {
    /* игнорируем: язык просто не запомнится */
  }
}

/* --- переключатель языка --- */

document.querySelectorAll('[data-lang-set]').forEach((btn) => {
  btn.addEventListener('click', () => applyLang(btn.dataset.langSet));
});

/* --- появление блоков при прокрутке --- */

const revealTargets = document.querySelectorAll('[data-reveal]');

if ('IntersectionObserver' in window) {
  const revealer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('is-visible');
      revealer.unobserve(entry.target);
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });

  revealTargets.forEach((el, index) => {
    el.style.transitionDelay = `${Math.min(index % 4, 3) * 70}ms`;
    revealer.observe(el);
  });
} else {
  revealTargets.forEach((el) => el.classList.add('is-visible'));
}

/* --- тень шапки при прокрутке --- */

const header = document.querySelector('.site-header');

if (header) {
  const onScroll = () => header.classList.toggle('is-scrolled', window.scrollY > 8);
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });
}

/* --- кнопка «наверх» --- */

const toTop = document.querySelector('[data-to-top]');

if (toTop) {
  const revealToTop = () => toTop.classList.toggle('is-visible', window.scrollY > 480);

  revealToTop();
  window.addEventListener('scroll', revealToTop, { passive: true });

  toTop.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
    /* фокус на начало документа, иначе остаётся на невидимой кнопке */
    const brand = document.querySelector('.site-header .brand');
    if (brand) brand.focus({ preventScroll: true });
  });
}

/* --- копирование команд развёртывания --- */

document.querySelectorAll('[data-copy]').forEach((block) => {
  const button = block.querySelector('.copy-btn');
  const code = block.querySelector('pre');
  if (!button || !code) return;

  button.addEventListener('click', async () => {
    const dict = I18N[document.documentElement.lang] || I18N[DEFAULT_LANG];
    try {
      await navigator.clipboard.writeText(code.textContent.trim());
      button.textContent = dict['a11y.copied'];
      button.classList.add('is-done');
    } catch (err) {
      button.textContent = code.textContent.trim().split('\n')[0];
    }
    setTimeout(() => {
      button.textContent = dict['a11y.copy'];
      button.classList.remove('is-done');
    }, 1800);
  });
});

applyVersion();
applyLang(initialLang());
