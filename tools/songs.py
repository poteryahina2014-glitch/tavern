"""Песни для раздела «Песни»: таблицы «English | Перевод» (markdown) → SQL-файл «— данные» для baza.mjs.

  python tools/songs.py "<папка или .md файлы>" --out "supabase/0NN_песни — данные.sql"   — собрать SQL
  python tools/songs.py "<файлы>" --show                                                  — только показать разбор

Имя файла — «Название - Исполнитель.md». Жирная строка таблицы — подпись части (берётся русская), пустая — промежуток,
в ячейке может быть много строк через <br> (тогда строки английской и русской ячеек идут парами).
Тексты песен — только в базе (репозиторий открытый), поэтому файл «— данные» в .gitignore.
Повторный запуск SQL песню с тем же названием и исполнителем не задваивает, а заменяет текст.
"""
import json, re, sys, pathlib
from itertools import zip_longest

def cells(line):
    s = line.strip()
    if s.startswith('|'): s = s[1:]
    if s.endswith('|'): s = s[:-1]
    return [c.strip().replace('\xa0', ' ') for c in s.split('|')]

def clean(s):
    return re.sub(r'\s+', ' ', s.replace('**', '')).strip()

def parse(text):
    out, warn = [], []
    gap = lambda: out and 'g' not in out[-1] and out.append({'g': 1})
    in_table = False
    for raw in text.split('\n'):
        if not raw.strip().startswith('|'):
            if in_table: gap()
            in_table = False
            continue
        cs = cells(raw)
        if all(re.fullmatch(r':?-{3,}:?', c) for c in cs if c) and any(cs): continue      # |---|---|
        en, ru = (cs + ['', ''])[:2]
        if not in_table and re.fullmatch(r'english', clean(en), re.I): in_table = True; continue  # заголовок
        in_table = True
        if not en and not ru: gap(); continue
        if en.startswith('**') and en.endswith('**') and '<br>' not in en:
            out.append({'s': clean(ru) or clean(en)}); continue
        E, R = re.split(r'<br\s*/?>', en), re.split(r'<br\s*/?>', ru)
        while E and not E[-1].strip(): E.pop()
        while R and not R[-1].strip(): R.pop()
        if len(E) != len(R): warn.append(f'строк {len(E)} англ. / {len(R)} рус.: «{clean(E[0]) if E else ""}…»')
        for e, r in zip_longest(E, R, fillvalue=''):
            e, r = clean(e), clean(r)
            if not e and not r: gap()
            elif re.fullmatch(r'\*\*.*\*\*', e.strip()) or (e.startswith('**') and e.endswith('**')): out.append({'s': clean(r) or clean(e)})
            else: out.append({'e': e, 'r': r})
        if len(E) > 1: gap()
    while out and 'g' in out[-1]: out.pop()
    while out and 'g' in out[0]: out.pop(0)
    return out, warn

def files(args):
    for a in args:
        p = pathlib.Path(a)
        yield from (sorted(p.glob('*.md')) if p.is_dir() else [p])

def q(s): return "'" + s.replace("'", "''") + "'"

def main():
    args = sys.argv[1:]
    show = '--show' in args
    out = args[args.index('--out') + 1] if '--out' in args else None
    paths = [a for i, a in enumerate(args) if not a.startswith('--') and (i == 0 or args[i - 1] != '--out')]
    rows = []
    for f in files(paths):
        title, _, artist = f.stem.partition(' - ')
        lines, warn = parse(f.read_text(encoding='utf-8'))
        n = sum('e' in x for x in lines)
        print(f'{title} — {artist}: строк {n}, подписей {sum("s" in x for x in lines)}', *(['  ⚠ ' + w for w in warn]), sep='\n')
        if show:
            for x in lines: print('   ', x.get('s') and f'[{x["s"]}]' or ('' if 'g' in x else f'{x["e"]}  |  {x["r"]}'))
        if not n: sys.exit(f'СТОП: в «{f.name}» не нашлось строк')
        rows.append((title.strip(), artist.strip(), lines))
    if not out: return
    owner = '(select user_id from tasks group by user_id order by count(*) desc limit 1)'
    sql = ['-- Песни для раздела «Песни» Таверны (собрано tools/songs.py). Личное: тексты песен — только в базе, файл в .gitignore.',
           '-- Добавляет песни; песню с тем же названием и исполнителем — заменяет текстом из файла. Других данных не трогает.']
    for t, a, ls in rows:
        j = json.dumps(ls, ensure_ascii=False)
        sql.append(f"update t_songs set lines = {q(j)}::jsonb where user_id = {owner} and title = {q(t)} and artist = {q(a)};")
        sql.append(f"insert into t_songs (user_id, title, artist, lines) select {owner}, {q(t)}, {q(a)}, {q(j)}::jsonb\n"
                   f"  where not exists (select 1 from t_songs where user_id = {owner} and title = {q(t)} and artist = {q(a)});")
    pathlib.Path(out).write_text('\n'.join(sql) + '\n', encoding='utf-8')
    print('Записано:', out)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
