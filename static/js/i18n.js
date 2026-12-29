// Cat_flip — i18n del front (fase 1: catálogo activo + selector de idioma).
// El servidor inyecta window.CATFLIP_LANG y window.CATFLIP_I18N; el texto
// español es la clave y el fallback. El cambio de idioma guarda la cookie y
// recarga: el servidor vuelve a renderizar la plantilla en ese idioma.
(function () {
  function setLanguage(lang) {
    document.cookie = 'catflip_lang=' + encodeURIComponent(lang) +
      '; Path=/; Max-Age=' + (365 * 24 * 60 * 60) + '; SameSite=Lax';
    window.location.reload();
  }

  function currentLanguage() {
    return (window.CATFLIP_LANG || document.documentElement.lang || 'es') === 'en' ? 'en' : 'es';
  }

  function toggleLanguage() {
    setLanguage(currentLanguage() === 'en' ? 'es' : 'en');
  }

  function t(text, vars) {
    var catalog = window.CATFLIP_I18N || {};
    var out = (currentLanguage() === 'en' && Object.prototype.hasOwnProperty.call(catalog, text))
      ? catalog[text]
      : text;
    if (vars) {
      Object.keys(vars).forEach(function (key) {
        out = out.split('{' + key + '}').join(String(vars[key]));
      });
    }
    return out;
  }

  window.setLanguage = setLanguage;
  window.toggleLanguage = toggleLanguage;
  window.t = t;
})();
