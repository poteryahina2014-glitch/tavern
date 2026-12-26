// Темы Таверны: «Терновый лес» светлая и тёмная, прежний вид + общие из themes.js. Загружается до страницы — без мигания.
// themes.js — общий файл приложений, его не меняем: свои темы добавляются к набору отсюда, их цвета — в vid.css
// (у прежнего вида — в style.css), поэтому строка цветов пустая.
// Пока тему не выбрали — светлая, за телефоном не меняется (решение Юли 25.12.2026); прежний вид — по телефону, как был.
(() => {
  const T = Themes.THEMES, rest = { ...T }, root = document.documentElement, half = (a, b) => `linear-gradient(135deg,${a} 50%,${b} 50%)`;
  Object.keys(T).forEach(k => delete T[k]);
  T.dark = ['Тёмная', half('#14362b', '#0c0f12'), true, ''];
  T.old = ['Прежний вид', half('#9a4b26', '#f3ece0'), false, ''];
  Object.assign(T, rest);
  // полоска телефона над приложением — цвет шапки
  const px = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const hex = c => { px.fillStyle = c; px.fillRect(0, 0, 1, 1); return '#' + [...px.getImageData(0, 0, 1, 1).data].slice(0, 3).map(v => v.toString(16).padStart(2, '0')).join(''); };
  const bar = () => { const m = document.querySelector('meta[name="theme-color"]'); if (m) m.content = root.dataset.palette === 'old' ? '#8a4524' : hex(getComputedStyle(root).getPropertyValue('--band').trim()); };
  new MutationObserver(bar).observe(root, { attributes: true, attributeFilter: ['data-palette'] });
  Themes.init({ key: 'tavern_theme', own: ['Светлая', half('#14362b', '#fff')] });
})();
