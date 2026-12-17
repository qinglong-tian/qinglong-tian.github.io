// Light/dark theme switch. The choice is remembered in localStorage under
// "theme"; an inline script in <head> applies it before the page paints.
(function () {
  var root = document.documentElement;
  var button = document.querySelector('[data-theme-toggle]');
  var themeColor = document.querySelector('meta[name="theme-color"]');
  if (!button) return;

  function render() {
    var dark = root.classList.contains('dark');
    button.textContent = dark ? 'Light theme' : 'Dark theme';
    if (themeColor) themeColor.setAttribute('content', dark ? '#17191a' : '#fbfaf7');
  }

  button.addEventListener('click', function () {
    var dark = !root.classList.contains('dark');
    root.classList.toggle('dark', dark);
    try {
      localStorage.setItem('theme', dark ? 'dark' : 'light');
    } catch (error) {
      // Storage can be unavailable (private browsing); the switch still works for this page.
    }
    render();
  });

  button.hidden = false;
  render();
})();
