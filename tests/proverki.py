r"""Проверки Таверны: сами нажимают кнопки в невидимом браузере (Edge) и сравнивают с тем, как должно быть.
Страница — настоящий docs\index.html, а база поддельная: в проверках нажатий — в памяти страницы (из docs\test-mock.html),
в проверке «без интернета» — маленький сервер на этом ПК. Настоящая база недоступна: чужие адреса закрыты.
Нужен интернет: supabase-js и JSZip берутся оттуда же, откуда у программы (cdn.jsdelivr.net, cdnjs.cloudflare.com).

Запуск:  py -3.12 -X utf8 tests\proverki.py             (все проверки)
         py -3.12 -X utf8 tests\proverki.py --only 3    (одна)
         py -3.12 -X utf8 tests\proverki.py --polomki   (проба самих проверок: ломает КОПИИ программы и смотрит, заметят ли)
         --docs ПАПКА — проверить копию программы
Ответ: 0 — всё прошло, 1 — есть ошибки в программе, 2 — проверки не запустились или не уложились во время.
"""
import argparse, concurrent.futures, datetime, functools, http.server, json, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.parse, uuid

sys.stdout.reconfigure(encoding="utf-8")
LIMIT = 300          # секунд на всё
WAIT = 5000          # мс на одно действие
HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(os.path.dirname(HERE), "docs")
CDN = ("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@", "https://cdnjs.cloudflare.com/ajax/libs/jszip/")

try:
    from playwright.sync_api import sync_playwright, expect, Error as PWError
except ImportError:
    print("Нет библиотеки Playwright:  py -3.12 -m pip install -r \"1. Общее\\requirements.txt\"")
    sys.exit(2)
expect.set_options(timeout=WAIT)


def read(docs, name):
    with open(os.path.join(docs, name), encoding="utf-8") as f:
        return f.read()


def page_html(docs):
    """Настоящая страница с поддельной базой: разметка — из index.html, а не из test-mock.html (та отстаёт)."""
    fake = re.search(r"<script>\s*//[^\n]*Заглушка Supabase.*?</script>", read(docs, "test-mock.html"), re.S)
    html, n1 = re.subn(r"<script[^>]*supabase-js[^>]*></script>", lambda m: fake.group(0) if fake else "", read(docs, "index.html"))
    html, n2 = re.subn(r'<script src="config\.js"></script>', '<script>const CONFIG={url:"",key:""};</script>', html)
    if not fake or n1 != 1 or n2 != 1:
        raise RuntimeError("index.html или test-mock.html поменялись: не собрать тестовую страницу")
    return html


class App:
    """Одна чистая страница программы и действия на ней."""

    def __init__(self, browser, base, html, width, height):
        self.where, self.bad, self.asked, self.yes = "открытие", [], [], False
        self.ctx = browser.new_context(viewport=dict(width=width, height=height), service_workers="block",
                                       has_touch=width < 600, is_mobile=width < 600)
        self.ctx.set_default_timeout(WAIT)
        self.ctx.route("**/*", self._net(base, html))
        p = self.p = self.ctx.new_page()
        p.on("pageerror", lambda e: self.bad.append("сбой программы: " + str(e).split("\n")[0]))
        p.on("console", lambda m: self.bad.append("ошибка в журнале: " + m.text) if m.type == "error" else None)
        p.on("dialog", self._dialog)
        # часы страницы — полдень: проверка около полуночи не должна перескочить на другой день
        p.clock.install(time=datetime.datetime.combine(datetime.date.today(), datetime.time(12)))
        p.goto(base + "/test")
        self.opened()

    def _dialog(self, d):
        self.asked.append(d.message)
        d.accept() if self.yes else d.dismiss()

    def _net(self, base, html):
        def go(route):
            u = route.request.url
            if u == base + "/test":
                return route.fulfill(body=html, content_type="text/html; charset=utf-8")
            if u.startswith(base) or u.startswith("data:") or u.startswith(CDN):
                return route.continue_()
            self.bad.append("программа полезла в сеть: " + str(urllib.parse.urlsplit(u).hostname))
            route.abort()
        return go

    def opened(self):
        expect(self.p.locator("#tabs"), "Программа не открылась").to_be_visible()
        expect(self.p.locator("#main .empty"), "Программа не открылась").to_have_count(0)

    def reload(self):
        self.p.reload()
        self.opened()

    def step(self, text):
        self.where = text

    def js(self, code, arg=None):
        return self.p.evaluate(code, arg)

    def pause(self):
        """человек нажимает не чаще раза в секунду (программа глушит нажатия сразу после смены экрана)"""
        self.p.clock.fast_forward(1000)

    def click(self, sel, **k):
        self.pause()
        (self.p.locator(sel) if isinstance(sel, str) else sel).click(**k)

    def still(self):
        """дождаться конца движения: места, размеры и цвета мерить, когда экран встал"""
        self.pause()
        self.js("async()=>{for(let i=0;i<60&&document.getAnimations().some(x=>x.playState=='running');i++)await new Promise(r=>requestAnimationFrame(r))}")

    def tab(self, name):
        self.click(f"#tabs [data-tab={name}]")
        expect(self.p.locator(f"#tabs [data-tab={name}]"), f"Вкладка {name} не выделилась").to_have_attribute("aria-pressed", "true")

    def text(self, sel):
        return self.p.locator(sel).first.inner_text().strip()

    def eq(self, got, want, msg):
        """got — значение или функция (тогда ждём: запись в базу идёт не мгновенно)"""
        if callable(got):
            end = time.time() + WAIT / 1000
            while (v := got()) != want and time.time() < end:
                self.p.wait_for_timeout(50)
        else:
            v = got
        if v != want:
            raise AssertionError(f"{msg}: должно быть {want!r}, а сейчас {v!r}")

    def ok(self, cond, msg):
        if not cond:
            raise AssertionError(msg)

    def see(self, sel, n, msg):
        expect(self.p.locator(sel), msg).to_have_count(n)

    def has(self, sel, text, msg):
        expect(self.p.locator(sel), msg).to_contain_text(text)

    # --- база
    def card(self, word):
        """карточка в базе; срок — через сколько дней"""
        return self.js("""w=>{const c=__DB.t_cards.find(c=>c.word===w);if(!c)return null;const n=new Date();n.setHours(0,0,0,0);
            const [y,m,d]=c.due.split('-').map(Number);return {...c,days:Math.round((new Date(y,m-1,d)-n)/864e5)}}""", word)

    def days(self, word):
        c = self.card(word)
        return c and c["days"]

    def rows(self, table):
        return self.js("t=>__DB[t].length", table)


# ---------------------------------------------------------------- проверки нажатий

def c_tabs(a):
    a.step("«Сегодня»")
    a.eq(a.text(".hnum"), "3", "Слов на повторение")
    a.eq(a.text("#cntDue"), "3", "Число на вкладке")
    a.see("[data-text]", 1, "Текст на перечитывание")
    a.see("[data-lesson='02']", 1, "Следующий урок — второй")
    a.step("каждая вкладка открывает своё")
    total = len(json.loads(read(a.docs, "lessons/index.json")))
    for name, sel, n in (("lessons", "[data-lesson]", total), ("words", "[data-card]", 5), ("books", "#addB", 1), ("songs", "[data-song]", 2), ("today", ".hero", 1)):
        a.tab(name)
        a.see("#main " + sel, n, f"На вкладке {name} не то")
        a.see("#tabs [aria-pressed=true]", 1, "Выделена должна быть одна вкладка")
    a.step("быстрые нажатия по вкладкам не теряются")
    a.js("()=>{for(const t of ['lessons','words','songs','books'])document.querySelector(`#tabs [data-tab=${t}]`).click()}")
    a.see("#addB", 1, "После быстрых нажатий открыта не последняя вкладка")
    a.step("вкладка помнится после обновления страницы")
    a.reload()
    a.see("#addB", 1, "Открылась другая вкладка")
    a.step("песня: перевод построчно, ✕ возвращает к списку")
    a.tab("songs")
    a.click("[data-song=s1]")
    a.has(".lyr", "Фонарь горит у двери", "Нет перевода строки")
    a.click("#lx")
    a.see("[data-song]", 2, "✕ не вернул к песням")
    a.step("справка открывается и закрывается")
    a.click("#help")
    a.has("#modalRoot .ver", "Версия", "В справке нет версии")
    a.click("#hc")
    a.see("#modalRoot .modal", 0, "Справка не закрылась")


def c_review(a):
    p = a.p
    a.click("#goReview")
    a.step("сначала просроченное, перевод спрятан")
    a.eq(a.text(".rword"), "cloak", "Первым идёт самое просроченное")
    expect(p.locator(".rtr"), "Перевод виден до «Показать»").not_to_be_visible()
    a.step("двойной щелчок «Показать» слово не оценивает")
    a.click("#show")
    a.js("()=>document.querySelector('[data-g]').click()")  # второе нажатие сразу, без паузы
    a.eq(a.text(".rword"), "cloak", "Двойной щелчок оценил слово")
    expect(p.locator(".rtr"), "Перевод не показан").to_have_text("плащ")
    a.see("[data-g]", 4, "Кнопок оценки")
    marks, words = {"cloak": 2, "tavern": 0, "hearth": 3}, []
    a.step("оценки по кругу")
    for _ in range(3):
        w = a.text(".rword")
        words.append(w)
        if p.locator("#show").count():
            a.click("#show")
        a.click(f"[data-g='{marks[w]}']")
    a.eq(sorted(words), ["cloak", "hearth", "tavern"], "Слова на сегодня")
    a.step("«Не помню» возвращается в конце")
    a.eq(a.text(".rword"), "tavern", "«Не помню» не вернулось")
    a.eq(a.text(".topbar .meta"), "2 / 3", "«Не помню» двигает полосу")
    a.pause()
    p.keyboard.press("Space")
    a.pause()
    p.keyboard.press("3")
    a.has(".rcard.done", "3 слова", "Повторение не закончилось")
    a.step("сроки и журнал в базе")
    a.eq(lambda: [a.days(w) for w in ("tavern", "cloak", "hearth", "coin", "stew")], [1, 3, 10, 5, 1], "Сроки (не помню — завтра, помню, легко, остальные не тронуты)")
    a.eq(a.card("tavern")["lapses"], 1, "Забытое не отмечено")
    a.eq(a.rows("t_log"), 3, "Записей в журнале повторений")
    a.click("#rq")
    a.eq(a.text(".hnum"), "✓", "На сегодня должно быть всё")
    expect(p.locator("#cntDue"), "Число на вкладке не ушло").not_to_be_visible()
    a.step("тренировка сроки не меняет")
    a.click("#goTrain")
    a.click("#show")
    a.see("[data-g]", 2, "Кнопок в тренировке")
    a.click("[data-g='2']")
    a.click("#rx")
    a.eq([a.days(w) for w in ("tavern", "cloak", "hearth", "coin", "stew")], [1, 3, 10, 5, 1], "Тренировка сдвинула сроки")


# верный ответ — из самого урока: слово на экране (или его предложение) → какая кнопка верная
ANSWER = """()=>{const l=__tav.L['02'],q=s=>document.querySelector('#main '+s),x=q('.xw'),
  w=l.words.find(w=>x?w.w===x.textContent:w.ex_ru===q('.xbox .meta').textContent),want=x?w.tr:__tav.formIn(w);
  const o=[...document.querySelectorAll('#main [data-o]')].map(b=>b.textContent);
  const all=['01','02'].flatMap(k=>__tav.L[k].words),odd=x?[]:o.filter(t=>!all.some(z=>__tav.optText(z,w)===t));
  return {w:w.w,i:o.indexOf(want),n:o.length,odd,kind:x?'tr':'gap'}}"""


def c_lesson(a):
    p = a.p
    prog = lambda: a.text(".xbar .meta")

    def answer(right=True):
        a.pause()
        q = a.js(ANSWER)
        a.ok(q["i"] >= 0 and q["n"] == 4, f"Среди вариантов нет верного ({q['w']})")
        a.eq(q["odd"], [], f"Варианты не в той форме, что ответ ({q['w']})")
        p.locator(f"[data-o='{q['i'] if right else (q['i'] + 1) % 4}']").click()
        return q

    les = json.loads(read(a.docs, "lessons/02.json"))
    a.tab("lessons")
    a.click("[data-lesson='02']")
    a.step("1. Слова")
    a.see("#main .wrow", 10, "Слов в уроке")
    a.see("#main .wrow .pic svg", 10, "Нарисованных картинок")
    a.click("#next")
    a.step("2. Практика: ошибка возвращается в конец, счёт не портит")
    a.eq(prog(), "0 / 20", "Счётчик в начале")
    miss = answer(False)
    a.see(".opt.bad", 1, "Ошибка не отмечена")
    a.see(".opt.ok", 1, "Верный ответ не показан")
    a.eq(prog(), "0 / 20", "Ошибка сдвинула счётчик")
    a.click("#next")
    for n in range(1, 7):
        answer()
        a.eq(prog, f"{n} / 20", "Счётчик")
    a.pause()
    a.step("прервала и обновила страницу — с того же места")
    a.click("#lx")
    a.has("[data-lesson='02'] .badge", "6/20", "В списке нет места, где остановилась")
    a.reload()
    a.has("[data-lesson='02'] .badge", "6/20", "После обновления место потерялось")
    a.click("[data-lesson='02']")
    a.eq(prog(), "6 / 20", "Урок начался не с того места")
    kinds, last = set(), None
    for n in range(7, 21):
        last = answer()
        kinds.add(last["kind"])
        a.eq(prog, f"{n} / 20", "Счётчик")
    a.eq((last["w"], last["kind"]), (miss["w"], miss["kind"]), "Ошибка не вернулась в конце")
    a.eq(kinds, {"tr", "gap"}, "Виды упражнений")
    a.pause()
    a.step("3. История; слова стали карточками на завтра")
    a.see("#main .reader p", len(les["story"]), "Абзацев истории")
    a.eq([a.days(w["w"]) for w in les["words"]], [1] * 10, "Карточки слов урока")
    a.see("#main .steps .cur", 1, "Не видно, какой шаг открыт")
    a.step("к словам и обратно")
    a.click("[data-step='0']")
    a.see("#main .wrow", 10, "Назад к словам не пускает")
    a.click("[data-step='2']")
    a.click("#next")
    a.step("4. Вопросы: «Дальше» — после всех ответов")
    n = len(les["questions"])
    a.see("#main .qbox", n, "Вопросов")
    expect(p.locator("#next"), "«Дальше» до ответов").to_be_disabled()
    for i, q in enumerate(les["questions"]):
        a.click(f"[data-q='{i}'][data-i='{q['a'] if i else (q['a'] + 1) % len(q['o'])}']")
    a.has(".foot", f"{n - 1} / {n}", "Счёт ответов (один нарочно неверный)")
    a.step("5. Итог: оценка записана, урок пройден")
    a.click("#next")
    a.see("[data-r]", 3, "Кнопок оценки")
    a.click("[data-r=yes]")
    a.see("#tabs:not([hidden])", 1, "После оценки урок не закрылся")
    a.has("[data-lesson='02'] .badge", "✓", "Урок не отмечен пройденным")
    a.eq(a.js("()=>__DB.t_lessons.map(x=>x.lesson)"), ["01", "02"], "Пройденные уроки в базе")
    a.eq(a.js("()=>{const t=__DB.t_texts.find(t=>t.ref==='lesson:02');return [t.rating,t.ivl]}"), ["yes", 7], "Оценка текста в базе")
    a.tab("today")
    a.see("[data-lesson='03']", 1, "Следующим должен стать третий урок")


def c_book(a):
    p = a.p
    a.tab("books")
    a.step("загрузить книгу")
    p.set_input_files("#epub", os.path.join(a.docs, "test-book.epub"))
    a.see("[data-book]", 1, "Книга не появилась")
    n = a.js("()=>__DB.t_books[0].chapters")
    a.eq((n >= 2, a.rows("t_chapters")), (True, n), "Главы в базе")
    a.step("открыть главу")
    a.click("[data-book]")
    ch = lambda i: a.js("i=>__DB.t_chapters.find(c=>c.n===i)", i)
    first = ch(0)
    a.has(".story-t", first["title"], "Заголовок главы")
    a.see("#main .reader p", len(first["body"].split("\n")), "Абзацев в главе")
    a.step("окошко перевода")
    w = a.js("""()=>{for(const s of document.querySelectorAll('#main .w')){const f=__tav.lookup(s.dataset.w);
        if(f.tr&&!f.card&&f.key===s.dataset.w.toLowerCase()&&f.key.length>4){s.id='proba';return {raw:s.dataset.w,key:f.key,tr:f.tr}}}return null}""")
    a.ok(w, "В главе нет слова с переводом")
    a.click("#proba")
    a.has("#sheet .str", w["tr"], "Перевод слова")
    a.has("#sheet .sw", w["raw"], "Само слово в окошке")
    a.see("#main .w.sel", 1, "Слово в тексте не выделено")
    a.ok(w["raw"] in (p.locator("#sheet a.btn").get_attribute("href") or ""), "Переводчик открывает другое слово")
    a.still()
    a.ok(a.js("()=>document.querySelector('#proba').getBoundingClientRect().bottom<=document.querySelector('#sheet').getBoundingClientRect().top+1"), "Окошко закрыло слово")
    a.step("«Не понимаю» — карточка с предложением; второй раз — снять")
    a.click("#unk")
    a.see("#main .w.sel.unk", 1, "Слово не отмечено")
    c = a.card(w["key"])
    a.ok(c and c["days"] == 1 and c["tr"] == w["tr"] and w["raw"] in c["ex"] and c["src"].startswith("book:"), f"Карточка не та: {c}")
    a.click("#unk")
    a.see("#main .w.unk", 0, "Отметка не снялась")
    a.eq(a.card(w["key"]), None, "Карточка осталась")
    a.step("другое слово и ✕")
    a.click("#sx")
    expect(p.locator("#sheet"), "Окошко не закрылось").not_to_be_visible()
    a.step("листать, оценить, место помнится")
    a.click("#bn")
    a.has(".story-t", ch(1)["title"], "› не открыл следующую главу")
    a.click("#bp")
    a.has(".story-t", first["title"], "‹ не вернул назад")
    a.click("[data-r=part]")
    a.has(".story-t", ch(1)["title"], "После оценки не открылась следующая")
    a.eq(a.js("()=>{const t=__DB.t_texts.find(t=>t.ref.startsWith('book:'));return [t.ref.split(':').slice(2).join(':'),t.rating,t.ivl]}"), ["0:0", "part", 3], "Оценка в базе")
    a.eq(lambda: a.js("()=>__DB.t_books[0].pos"), 1001000, "Место в книге")
    a.click("#lx")
    a.has("[data-book] .badge", f"2 / {n}", "Место в списке книг")


def c_words(a):
    p = a.p
    a.tab("words")
    a.step("поиск по-русски и по-английски")
    p.fill("#wq", "плащ")
    a.see("[data-card]", 1, "Поиск по переводу")
    p.fill("#wq", "lantern")
    a.see("[data-card]", 0, "Нашлось лишнее")
    a.step("не нашлось — ＋ подставляет слово")
    a.click("#addW")
    expect(p.locator("#cw"), "Слово не подставилось").to_have_value("lantern")
    p.fill("#ct", "фонарь")
    a.step("щелчок мимо с набранным — вопрос")
    a.pause()
    p.mouse.click(3, 3)
    a.eq(a.asked, ["Закрыть без сохранения?"], "Вопрос перед закрытием")
    a.see("#modalRoot .modal", 1, "Окно закрылось, набранное пропало")
    a.click("#cs")
    a.see("#modalRoot .modal", 0, "Окно не закрылось")
    c = a.card("lantern")
    a.eq((c["tr"], c["days"], c["src"]), ("фонарь", 1, "manual"), "Новое слово в базе")
    a.step("изменить")
    a.click("[data-card]")
    p.fill("#cn", "Кривой фонарь")
    a.click("#cs")
    a.see("#modalRoot .modal", 0, "Окно не закрылось")
    a.eq(a.card("lantern")["note"], "Кривой фонарь", "Ассоциация в базе")
    a.step("удалить — после вопроса")
    a.click("[data-card]")
    a.yes = True
    a.click("#cdel")
    a.eq(a.asked[1:], ["Удалить «lantern»?"], "Вопрос перед удалением")
    a.see("[data-card]", 0, "Слово осталось на экране")
    a.eq(a.card("lantern"), None, "Слово осталось в базе")


# Читаемость: настоящий цвет каждой надписи против настоящего фона под ней (норма 4,5; крупный шрифт — 3).
READ = r"""()=>{const c=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
const px=(s,b)=>{c.clearRect(0,0,1,1);c.fillStyle=`rgb(${b})`;c.fillRect(0,0,1,1);c.fillStyle=s;c.fillRect(0,0,1,1);return [...c.getImageData(0,0,1,1).data].slice(0,3)};
const lum=a=>{const f=a.map(v=>(v/=255)<=.03928?v/12.92:((v+.055)/1.055)**2.4);return .2126*f[0]+.7152*f[1]+.0722*f[2]};
const bad={};let n=0;document.querySelectorAll('body *').forEach(e=>{
if(e.closest('script,style,.pic,:disabled,.leaving')||![...e.childNodes].some(x=>x.nodeType==3&&/[\p{L}\d]/u.test(x.data)))return;
const r=e.getBoundingClientRect(),s=getComputedStyle(e);if(!r.width||s.visibility=='hidden')return;n++;
const st=[];for(let x=e;x;x=x.parentElement)st.push(getComputedStyle(x).backgroundColor);let b=[255,255,255];st.reverse().forEach(z=>b=px(z,b));
const L=[lum(px(s.color,b)),lum(b)].sort((x,y)=>y-x),k=(L[0]+.05)/(L[1]+.05),z=parseFloat(s.fontSize);
if(k<(z>=24||(z>=18.6&&+s.fontWeight>=700)?3:4.5))bad[e.className+' «'+e.textContent.trim().slice(0,20)+'»']=+k.toFixed(2)});
return n<5?'надписей не нашлось':Object.entries(bad).map(x=>x.join(' ')).join('; ')}"""
PALS = ("dark", "old", "sage", "blue", "night", "own")


def c_themes(a):
    p = a.p
    pal = lambda: a.js("()=>document.documentElement.dataset.palette")
    a.step("не выбирала — светлая, даже когда телефон тёмный")
    p.emulate_media(color_scheme="dark")
    a.eq(pal(), "own", "Тема сменилась вслед за телефоном")
    a.step("шрифты — свои, из папки приложения")
    a.eq(a.js("async()=>{await document.fonts.load('16px Philosopher','Урок');await document.fonts.load('16px Literata','word');await document.fonts.ready;"
              "return [[...document.fonts].filter(f=>f.status=='error').length,...['Philosopher','Alegreya Sans','Literata'].map(n=>[...document.fonts].some(f=>f.family.includes(n)&&f.status=='loaded'))]}"),
         [0, True, True, True], "Шрифты не загрузились")
    a.step("шесть кружков в ⚙: цвет сразу, выбор помнится")
    a.click("#gear")
    a.see(".thm button", 6, "Кружков тем")
    size = lambda: a.js("()=>JSON.stringify(document.querySelector('#modalRoot .modal').getBoundingClientRect())")
    a.still()
    was, seen, bars = size(), set(), set()
    for k in PALS:
        a.click(f".thm [data-th={k}]")
        a.eq(pal, k, "Тема не включилась")
        a.see(".thm [aria-pressed=true]", 1, "Отмечен должен быть один кружок")
        a.eq(a.js("()=>localStorage.getItem('theme:tavern_theme')"), k, "Выбор не запомнился на устройстве")
        a.eq(lambda: a.js("()=>(window.__META||[]).at(-1)?.tavern_theme"), k, "Выбор не ушёл в аккаунт")
        if k != "old":  # у прежнего вида другие шрифты — и высота окна своя
            a.eq(size(), was, f"Окно настроек прыгнуло ({k})")
        seen.add(a.js("()=>getComputedStyle(document.body).backgroundColor+getComputedStyle(document.querySelector('.modal')).backgroundColor"))
        bars.add(a.js("()=>document.querySelector('meta[name=\"theme-color\"]').content"))
    a.eq(len(seen), 6, "Темы не отличаются цветом")
    a.ok(len(bars) >= 5, "Полоска телефона не меняет цвет с темой")
    a.step("размер текста меняет только английский текст")
    fs = lambda s: a.js("s=>parseFloat(getComputedStyle(document.querySelector(s)).fontSize)", s)
    before = (fs(".fsdemo p"), fs("#hc"))
    a.click("#fsp")
    a.eq((fs(".fsdemo p") > before[0], fs("#hc")), (True, before[1]), "A+ (текст вырос, кнопка прежняя)")
    a.click("#fsr")
    a.click(".thm [data-th=night]")
    a.click("#hc")
    a.step("после обновления страницы тема та же")
    a.reload()
    a.eq(pal(), "night", "Тема не пережила обновление")

    def look(name):
        a.step("читается: " + name)
        for k in PALS:
            if k == "old":  # бледные места прежнего вида оставлены как были (решение 26.12.2026)
                continue
            a.js("k=>Themes.apply(k)", k)
            a.still()
            a.eq(a.js(READ), "", f"Бледные надписи, тема {k}")
    look("сегодня")
    a.click("#goReview")
    a.click("#show")
    look("карточка слова")
    a.click("#rx")
    a.tab("lessons")
    a.click("[data-lesson='01']")
    a.click(p.locator("#main .w").nth(8))
    look("глава урока и окошко перевода")
    a.click("#lx")
    a.tab("words")
    a.click(p.locator("[data-card]").first)
    look("окно слова")


def c_phone(a):
    p = a.p

    def fits(name):
        a.still()
        a.eq(a.js("""()=>[...document.querySelectorAll('header button,#main button,#main input,#main .w,#sheet button,#modalRoot button,#modalRoot input')]
            .filter(e=>e.offsetWidth&&!e.closest('.emos,.leaving')).filter(e=>{const r=e.getBoundingClientRect();return r.left<-1||r.right>innerWidth+1}).map(e=>e.id||e.textContent.trim().slice(0,20))"""), [], f"За краем экрана ({name})")
        a.ok(a.js("()=>document.documentElement.scrollWidth<=innerWidth+1"), f"Экран ездит вбок ({name})")
    for t in ("today", "lessons", "words", "books", "songs"):
        a.tab(t)
        a.step("телефон, вкладка " + t)
        fits(t)
    a.tab("today")
    a.step("телефон: повторение")
    a.click("#goReview")
    top = lambda: a.js("()=>document.querySelector('.rbtns').getBoundingClientRect().top")
    a.still()
    y = top()
    a.click("#show")
    fits("оценки")
    a.ok(abs(top() - y) <= 1, "Кнопки прыгнули после «Показать»")
    a.click("#rx")
    a.step("телефон: урок и окошко перевода")
    a.tab("lessons")
    a.click("[data-lesson='02']")
    fits("слова урока")
    a.click("#next")
    fits("практика")
    a.click("#lx")
    a.click("[data-lesson='01']")
    a.click(p.locator("#main .w").nth(30))
    fits("глава")
    expect(p.locator("#unk"), "«Не понимаю» не видно").to_be_in_viewport()
    a.click("#sx")
    a.click("#lx")
    a.step("телефон: окно слова")
    a.tab("words")
    a.click(p.locator("[data-card]").first)
    fits("окно слова")
    expect(p.locator("#cs"), "«Сохранить» не видно").to_be_in_viewport()


# ---------------------------------------------------------------- без интернета: настоящие sw.js и supabase-js, серверы выключаются

USER = dict(id="00000000-0000-0000-0000-0000000000aa", aud="authenticated", role="authenticated", email="t@example.com", user_metadata={})
CARD = dict(id=str(uuid.uuid4()), user_id=USER["id"], word="tavern", tr="таверна", emoji="🍺", ex="A small tavern.", ex_ru=None, note=None, src="lesson:01",
            due="2026-12-01", ivl=1, ease=2.5, reps=1, lapses=0, last_seen="2026-11-30", created_at="2026-11-30T00:00:00Z")


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 64  # у стандартного 5: страница просит два десятка файлов разом, лишние соединения рвались
    allow_reuse_address = True

    def handle_error(self, request, client_address):
        pass  # страница закрылась посреди скачивания — не ошибка


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Site(Quiet):
    """«сайт»: отдаёт папку docs; swap — подменённые файлы, fail — файлы, которые не скачиваются"""
    swap, fail = {}, set()

    def do_GET(self):
        name = self.path.split("?")[0].lstrip("/")
        if name in self.fail:
            return self.send_error(503)
        if name in self.swap:
            b = self.swap[name].encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            return self.wfile.write(b)
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "max-age=600")  # как GitHub Pages
        super().end_headers()


class Base(http.server.BaseHTTPRequestHandler):
    """«база»: одна карточка, остальное пусто; записи принимает и забывает"""

    def log_message(self, *a):
        pass

    def go(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n)
        path = urllib.parse.urlsplit(self.path).path
        if path.startswith("/auth/v1/"):
            out = session() if path.endswith("/token") else USER
        elif self.command == "GET":
            out = [CARD] if path.endswith("/t_cards") else []
        else:
            out = json.loads(body or b"[]")
        b = json.dumps(out).encode()
        self.send_response(200)
        for k, v in (("Access-Control-Allow-Origin", "*"), ("Access-Control-Allow-Headers", "*, authorization"), ("Access-Control-Allow-Methods", "*"),
                     ("Access-Control-Expose-Headers", "Content-Range"), ("Content-Range", f"0-{max(0, len(out) - 1)}/{len(out)}"),
                     ("Content-Type", "application/json"), ("Content-Length", str(len(b)))):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    do_GET = do_POST = do_PATCH = do_DELETE = do_OPTIONS = go


def session():
    return dict(access_token="token-" + uuid.uuid4().hex, refresh_token="r", token_type="bearer", expires_in=3600, expires_at=int(time.time()) + 3600, user=USER)


def up(cls, port=0):
    s = Server(("127.0.0.1", port), cls)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, s.server_address[1]


def down(s):
    s.shutdown()
    s.server_close()


class Offline:
    """Приложение, которое уже стоит у Юли в прежней версии (tavern-old), и сайт, где вышла нынешняя."""

    def __init__(self, br, docs):
        self.where, self.bad, self.docs = "открытие", [], docs
        self.base, self.bp = up(Base)
        app, sw = read(docs, "app.js"), read(docs, "sw.js")
        https = 'location.protocol==="https:"'
        name = re.search(r"const CACHE = '(tavern-v\d+)'", sw)
        if app.count(https) != 1 or not name:
            raise AssertionError("app.js или sw.js поменялись: не собрать проверку без интернета")
        self.new = name.group(1)
        self.files = {"config.js": f"const CONFIG={{url:'http://127.0.0.1:{self.bp}',key:'sb_publishable_proba'}};", "app.js": app.replace(https, "true")}
        Site.swap = dict(self.files, **{"sw.js": sw.replace(self.new, "tavern-old"), "version.js": 'window.APP_VERSION="прежняя";'})
        Site.fail = set()
        self.site, self.sp = up(functools.partial(Site, directory=docs))
        self.url = f"http://127.0.0.1:{self.sp}/"
        self.ctx = br.new_context(viewport=dict(width=375, height=812))
        self.ctx.set_default_timeout(15000)
        self.ctx.add_init_script("if(!localStorage.getItem('sb-127-auth-token'))localStorage.setItem('sb-127-auth-token'," + json.dumps(json.dumps(session())) + ")")
        p = self.page()
        p.evaluate("async()=>{await (await caches.open('tasks-v4')).put('/tasks/',new Response('чужое'))}")
        self.wait(p, "async()=>!!navigator.serviceWorker.controller", "Прежняя версия не установилась")
        p.close()
        p = self.page()  # второй заход: прежняя версия сохранена целиком, вместе с уроками
        self.wait(p, "async()=>!!(await (await caches.open('tavern-old')).match('lessons/05.json'))", "Прежняя версия не сохранила уроки")
        p.close()

    def page(self):
        p = self.ctx.new_page()
        p.on("pageerror", lambda e: self.bad.append("сбой программы: " + str(e).split("\n")[0]))
        p.goto(self.url)
        return p

    def wait(self, p, code, msg, sec=20):
        end = time.time() + sec
        while not p.evaluate(code):
            if time.time() > end:
                raise AssertionError(msg)
            p.wait_for_timeout(150)

    def release(self, fail=()):
        """вышла новая версия, Юля один раз зашла с интернетом"""
        Site.swap, Site.fail = dict(self.files, **{"version.js": 'window.APP_VERSION="новая";'}), set(fail)
        p = self.page()
        expect(p.locator(".hero"), "С интернетом не открылось").to_be_visible()
        return p

    def installed(self, p):
        self.wait(p, f"async()=>{{const k=await caches.keys();return k.includes('{self.new}')&&!k.includes('tavern-old')}}", "Новая версия не установилась")

    def saved(self, p):
        """каких уроков и картинок нет среди сохранённого в новой версии"""
        return p.evaluate("""async([n,ids])=>{const c=await caches.open(n),no=[];for(const u of ['data/pics.json',...ids.map(x=>`lessons/${x}.json`)]){
            const r=await c.match(u);try{await r.json()}catch(e){no.push(u)}}return no}""", [self.new, [x["id"] for x in json.loads(read(self.docs, "lessons/index.json"))]])

    def close(self):
        self.ctx.close()
        down(self.base)
        if self.site:
            down(self.site)

    def off(self):
        down(self.site)
        self.site = None


def lessons_open(o, p):
    """сайт выключен: программа и все уроки — из сохранённого"""
    expect(p.locator("#top"), "Без интернета программа не открылась").to_be_visible()
    n = len(json.loads(read(o.docs, "lessons/index.json")))
    if p.evaluate("()=>Object.values(__tav.L).filter(l=>l.story.length).length") != n:
        raise AssertionError("Без интернета загрузились не все уроки")


def o_update(o):
    o.where = "обновилась, один заход с интернетом"
    p = o.release()
    o.installed(p)
    if no := o.saved(p):
        raise AssertionError("Не сохранились: " + ", ".join(no))
    if "tasks-v4" not in p.evaluate("()=>caches.keys()"):
        raise AssertionError("Стёрты сохранённые файлы другого приложения")
    p.close()
    o.where = "сайт выключен: уроки и картинки открываются из сохранённого"
    o.off()
    p = o.page()
    lessons_open(o, p)
    if p.evaluate("()=>APP_VERSION") != "новая":
        raise AssertionError("Без интернета открылась прежняя версия")
    p.locator("#tabs [data-tab=lessons]").click()
    p.wait_for_timeout(600)
    p.locator("[data-lesson='03']").click()
    expect(p.locator("#main .wrow .pic svg"), "В уроке нет картинок").to_have_count(10)
    p.close()
    o.where = "выключена и база: программа открывается, про связь — честно"
    down(o.base)
    p = o.page()
    lessons_open(o, p)
    expect(p.locator("#main"), "Нет слов «Нет связи»").to_contain_text("Нет связи")
    o.base, _ = up(Base, o.bp)
    o.where = "связь вернулась: «Повторить»"
    p.locator("#again").click()
    expect(p.locator("[data-lesson='03']"), "«Повторить» не загрузил данные").to_be_visible()


def o_broken(o):
    o.where = "урок не скачался — обновление не сорвалось, урок остался прежний"
    p = o.release(["lessons/05.json"])
    o.installed(p)
    if no := o.saved(p):
        raise AssertionError("Не сохранились: " + ", ".join(no))
    p.close()
    o.off()
    lessons_open(o, o.page())


def o_core(o):
    o.where = "не скачалась сама программа — остаётся прежняя версия, она открывается"
    p = o.release(["icons/icon-192.png"])
    # дождаться, чем кончилась установка, а не «сколько-то секунд»: на занятом компьютере она идёт дольше
    p.evaluate("""async()=>{const r=await navigator.serviceWorker.getRegistration();await r.update().catch(()=>{});const w=r.installing;
        if(w)await new Promise(ok=>{const f=()=>/redundant|activated/.test(w.state)&&ok();w.onstatechange=f;f()})}""")
    if "tavern-old" not in p.evaluate("()=>caches.keys()"):
        raise AssertionError("Недокачанное обновление стёрло прежнюю версию")
    p.close()
    o.off()
    lessons_open(o, o.page())


CHECKS = [("Вкладки, песня, справка", c_tabs, 1280, 800), ("Повторение слов и тренировка", c_review, 1280, 800), ("Урок по шагам", c_lesson, 1280, 800),
          ("Книга: глава и окошко перевода", c_book, 1280, 800), ("Слова: найти, добавить, изменить, удалить", c_words, 1280, 800),
          ("Темы, размер текста, читаемость", c_themes, 1280, 800), ("Телефон: всё помещается", c_phone, 375, 812),
          ("Без интернета сразу после обновления", o_update, 0, 0), ("Обновление: один урок не скачался", o_broken, 0, 0),
          ("Обновление: не скачалась сама программа", o_core, 0, 0)]

# ---------------------------------------------------------------- проба самих проверок
# (что сломано, файл, что найти, на что заменить); найти должно ровно один раз — иначе код изменился, поломку надо переписать.
A, W, V = "app.js", "sw.js", "vid.css"
BREAKS = [
    ("вкладка «Книги» открывает песни", A, "books:vBooks,songs:vSongs", "books:vSongs,songs:vSongs"),
    ("вкладка не помнится", A, 'ls.set("tab",tab);', ""),
    ("двойной щелчок «Показать» оценивает слово", A, 'm.shown=true;freeze();paint(vReview)};', 'm.shown=true;paint(vReview)};'),
    ("«Не помню» не возвращается", A, "m.again.add(c.id);m.q.push(c.id)", "m.again.add(c.id)"),
    ("оценка не пишется в базу", A, "updCard(c,patch).catch(()=>{});", "Object.assign(c,patch);"),
    ("«Легко» считается как «Помню»", A, "if(g===2)ivl=good;", "if(g>=2)ivl=good;"),
    ("ошибка в практике не возвращается", A, "if(x.pick!==x.w)m.ex.push(", "if(false)m.ex.push("),
    ("слова урока не становятся карточками", A, "await addCards(rows);if(rows.length)", "if(rows.length)"),
    ("ход урока теряется", A, "ls.set(lesKey(),a)}", "}"),
    ("пройденный урок не отмечается", A, "S.lessons.push(row)}", "}"),
    ("неверный ответ в пропусках", A, "optText(o,x.w))}</button>", "optText(o,o))}</button>"),
    ("перевод в окошке — не того слова", A, "const raw=span.dataset.w,f=lookup(raw)", 'const raw=span.dataset.w,f=lookup("tavern")'),
    ("«Не понимаю» без предложения", A, "ex:sentenceOf(span)", 'ex:""'),
    ("место в книге не помнится", A, "b.pos=v;", ""),
    ("оценка части книги — на соседнюю", A, "`book:${m.id}:${m.n}:${m.p}`", "`book:${m.id}:${m.n+1}:${m.p}`"),
    ("окно слова закрывается без вопроса", A, 'if(modalDirty&&modalDirty()&&!confirm("Закрыть без сохранения?"))return;', ""),
    ("тема не остаётся в аккаунте", "vid.js", "key: 'tavern_theme'", "key: 'tavern_tema'"),
    ("шрифт заголовков не загрузился", V, "url(fonts/philosopher-cyr.woff2)", "url(fonts/net.woff2)"),
    ("бледные подписи", V, None, "\n:root:not([data-palette=old]) .meta{color:#9aa39c !important}\n"),
    ("на телефоне кнопки за краем", "style.css", None, "\n@media(max-width:600px){.rbtns .btn{min-width:230px}}\n"),
    ("уроки не сохраняются при обновлении", W, "'data/pics.json', ...list.map(x => `lessons/${x.id}.json`)", "'data/pics.json'"),
    ("картинки слов не сохраняются", W, "['data/pics.json', ...list", "[...list"),
    ("нескачанный урок срывает обновление", W, """.catch(async () => {
    const old = await caches.match(u);
    if (old) await c.put(u, old);
  }).catch(() => {})""", ""),
    ("прежняя копия урока не берётся", W, "if (old) await c.put(u, old);", ""),
    ("обновление стирает файлы других приложений", W, "k.startsWith('tavern-') && ", ""),
    ("недокачанная программа ставится", W, "await c.addAll(SHELL.map(fresh));", "await Promise.all(SHELL.map(u => c.add(fresh(u)).catch(() => {})));"),
]


def polomki(breaks):
    t0, root, caught = time.time(), tempfile.mkdtemp(prefix="taverna-polomki-"), 0

    def run(docs):
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.abspath(__file__), "--docs", docs, "--first"], capture_output=True, text=True, encoding="utf-8", timeout=LIMIT + 60)
        return r.returncode, [l for l in r.stdout.splitlines() if l.startswith("НЕ ПРОШЛА")], r.stdout + r.stderr
    dst = shutil.copytree(DOCS, os.path.join(root, "целая"))
    rc, _, out = run(dst)
    if rc:
        print("Целая копия не прошла — сначала чинить проверки:\n" + out)
        return 2
    print("Целая копия: всё прошло", flush=True)
    jobs = []
    for n, (title, f, old, new) in enumerate(breaks, 1):
        dst = shutil.copytree(DOCS, os.path.join(root, str(n)))
        s = read(dst, f)
        if old is not None and s.count(old) != 1:
            print(f"{title}: «что найти» встретилось {s.count(old)} раз вместо одного — код изменился, поправь поломку")
            return 2
        with open(os.path.join(dst, f), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(s + new if old is None else s.replace(old, new))
        jobs.append((title, dst))
    pool = concurrent.futures.ThreadPoolExecutor(4)  # по четыре копии сразу: подряд — 9 минут
    for (title, _), (rc, lines, out) in zip(jobs, pool.map(lambda j: run(j[1]), jobs)):
        caught += bool(rc == 1 and lines)
        print(("ПОЙМАНО   " if rc == 1 and lines else "пропущено " if rc == 0 else "?         ") + title + "".join("\n            " + l[:230] for l in lines) + ("\n" + out if rc not in (0, 1) else ""), flush=True)
    print(f"\nПоймано {caught} из {len(breaks)}, {time.time() - t0:.0f} с. Копии: {root}")
    return 0 if caught == len(breaks) else 1


def reason(e):
    lines = [l.strip() for l in re.sub(r"\x1b\[[0-9;]*m", "", str(e)).splitlines() if l.strip()] or [type(e).__name__]
    act = next((l[13:].strip()[:120] for l in lines if l.startswith("Actual value:")), "")
    if isinstance(e, PWError):
        return "не удалось нажать или дождаться: " + next((l.replace("waiting for", "").strip(" -") for l in lines if "waiting for" in l), lines[0])
    return lines[0] + (f" (сейчас: {'такого на экране нет' if act == 'None' else act})" if act else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", default=DOCS)
    ap.add_argument("--only", type=int, choices=range(1, len(CHECKS) + 1))
    ap.add_argument("--first", action="store_true", help="остановиться на первой ошибке")
    ap.add_argument("--polomki", nargs="?", const="", metavar="СЛОВО", help="все поломки или только те, где в названии есть слово")
    o = ap.parse_args()
    if o.polomki is not None:
        return polomki([b for b in BREAKS if o.polomki in b[0]])
    try:
        html = page_html(o.docs)
    except (RuntimeError, OSError) as e:
        print("Не собрать тестовую страницу:", e)
        return 2

    def too_long():
        print(f"Не уложились в {LIMIT} с — остановлено, проверки не закончены", flush=True)
        os._exit(2)
    w = threading.Timer(LIMIT, too_long)
    w.daemon = True
    w.start()
    App.docs = o.docs
    _, port = up(functools.partial(Quiet, directory=o.docs))
    base, t0, bad, done = f"http://127.0.0.1:{port}", time.time(), 0, 0
    with sync_playwright() as pw:
        try:
            br = pw.chromium.launch(channel="msedge", headless=True)
        except PWError as e:
            print("Браузер не запустился:", str(e).splitlines()[0])
            return 2
        for n, (title, fn, width, height) in enumerate(CHECKS, 1):
            if o.only and o.only != n:
                continue
            a, t, err = None, time.time(), None
            try:
                a = App(br, base, html, width, height) if width else Offline(br, o.docs)
                fn(a)
                err = "; ".join(dict.fromkeys(a.bad))
            except (AssertionError, PWError) as e:
                err = reason(e) + (" | " + "; ".join(dict.fromkeys(a.bad)) if a and a.bad else "")
            except Exception as e:  # сбой в самой проверке — тоже «не прошла»
                err = f"{type(e).__name__}: {e}"
            done += 1
            if err:
                bad += 1
                print(f"НЕ ПРОШЛА {n}. {title} — шаг «{a.where if a else 'открытие'}»: {err}", flush=True)
            else:
                print(f"прошла    {n}. {title} ({time.time() - t:.1f} с)", flush=True)
            if a:
                a.close() if isinstance(a, Offline) else a.ctx.close()
            if err and o.first:
                break
        br.close()
    print(f"\n{'Всё прошло' if not bad else 'Не прошло: %d' % bad} — проверок {done}, {time.time() - t0:.0f} с")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
