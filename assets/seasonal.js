(function () {
  function getBlackFridayWindow(year) {
    var nov1 = new Date(year, 10, 1);
    var firstThuOffset = (4 - nov1.getDay() + 7) % 7;
    var fourthThuDay = 1 + firstThuOffset + 21;
    return {
      start: new Date(year, 10, fourthThuDay + 1, 0, 0, 0),
      end: new Date(year, 10, fourthThuDay + 4, 23, 59, 59)
    };
  }

  function resolveSeason(now) {
    var params = new URLSearchParams(window.location.search);
    var override = (params.get('season') || '').toLowerCase().trim();
    var valid = [
      'off', 'christmas', 'new-year', 'black-friday', 'halloween',
      'valentines', 'earth-day', 'star-wars-day', 'mid-year',
      'back-to-school', 'singles-day'
    ];
    if (valid.indexOf(override) !== -1) {
      return override === 'off' ? null : override;
    }

    var year = now.getFullYear();
    var month = now.getMonth();
    var day = now.getDate();

    if (month === 11 && day >= 1 && day <= 26) return 'christmas';
    if ((month === 11 && day === 31) || (month === 0 && day <= 2)) return 'new-year';
    var bf = getBlackFridayWindow(year);
    if (now >= bf.start && now <= bf.end) return 'black-friday';
    if (month === 9 && day >= 25 && day <= 31) return 'halloween';

    // Step 2: Optional extended global events
    if (month === 1 && day >= 10 && day <= 14) return 'valentines';
    if (month === 3 && day === 22) return 'earth-day';
    if (month === 4 && day === 4) return 'star-wars-day';
    if (month === 5 && day >= 20 && day <= 22) return 'mid-year';
    if ((month === 7 && day >= 15) || (month === 8 && day <= 5)) return 'back-to-school';
    if (month === 10 && day >= 10 && day <= 12) return 'singles-day';

    return null;
  }

  var LOGO_OVERLAYS = {
    christmas:
      '<svg viewBox="0 0 36 32" width="24" height="22" aria-hidden="true" ' +
      'style="position:absolute;top:-11px;left:-7px;pointer-events:none;transform:rotate(-16deg);filter:drop-shadow(0 1px 2px rgba(0,0,0,0.25));">' +
      '<path d="M6 21 C8 9, 20 3, 29 9 C24 12, 23 16, 25 21 Z" fill="#DC2626" stroke="#991B1B" stroke-width="1.2"/>' +
      '<rect x="4" y="19" width="23" height="6.5" rx="3.2" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1"/>' +
      '<circle cx="30" cy="10" r="3.6" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1"/>' +
      '</svg>',
    halloween:
      '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" ' +
      'style="position:absolute;top:-7px;right:-7px;pointer-events:none;filter:drop-shadow(0 1px 1px rgba(0,0,0,0.2));">' +
      '<path d="M12 3 C13 1, 15 2, 14 4" stroke="#15803D" stroke-width="2" fill="none" stroke-linecap="round"/>' +
      '<ellipse cx="12" cy="13" rx="8.5" ry="7" fill="#EA580C" stroke="#9A3412" stroke-width="1.2"/>' +
      '<polygon points="8.5,11 10,13 7,13" fill="#FEF3C7"/>' +
      '<polygon points="15.5,11 17,13 14,13" fill="#FEF3C7"/>' +
      '<path d="M8.5 16 Q12 18.5 15.5 16" stroke="#FEF3C7" stroke-width="1.4" fill="none" stroke-linecap="round"/>' +
      '</svg>',
    'earth-day':
      '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" ' +
      'style="position:absolute;top:-7px;right:-7px;pointer-events:none;filter:drop-shadow(0 1px 2px rgba(0,0,0,0.25));">' +
      '<circle cx="12" cy="12" r="10" fill="#2563EB" stroke="#FFFFFF" stroke-width="1.4"/>' +
      '<path d="M7.5 6.5 C9.5 5.5, 11.5 6.5, 11 8.5 C10.5 10.5, 8 10.5, 8.5 12.5 C9 14, 10.5 15.5, 9.5 17.5 C7.5 16.5, 6 14, 6 11.5 C6 9.5, 6.5 7.5, 7.5 6.5 Z" fill="#22C55E"/>' +
      '<path d="M14 5.5 C16.5 6.5, 18.5 9, 18.5 12 C18.5 14, 17 16, 15.5 16.5 C14.5 15, 15 13, 14 11.5 C13 10, 12.5 7.5, 14 5.5 Z" fill="#22C55E"/>' +
      '<path d="M7 9 A6 6 0 0 1 11 5.5" stroke="#93C5FD" stroke-width="1.2" fill="none" stroke-linecap="round"/>' +
      '</svg>'
  };

  var GREETINGS = {
    christmas: { text: 'Merry Christmas & Happy Holidays ✨', color: '#B91C1C' },
    'new-year': { text: 'Happy New Year! 🎆', color: '#420093' },
    'black-friday': { text: 'Black Friday · Cyber Week', color: '#AC3400' },
    halloween: { text: 'Happy Halloween', color: '#C2410C' },
    valentines: { text: "Happy Valentine's Day", color: '#BE123C' },
    'earth-day': { text: 'Happy Earth Day — 100% Local & Lightweight', color: '#15803D' },
    'star-wars-day': { text: 'May the 4th Be With You ✦', color: '#1D4ED8' },
    'mid-year': { text: 'Mid-Year Edition', color: '#A16207' },
    'back-to-school': { text: 'Back to School Ready', color: '#4338CA' },
    'singles-day': { text: '11.11 Global Celebration', color: '#6B21A8' }
  };

  var BAT_SVG =
    '<svg viewBox="0 0 36 18" width="24" height="12" aria-hidden="true">' +
    '<path d="M18 11 C15 6, 9 3, 2 7 C5 10, 8 11, 11 10 C12 13, 15 13, 18 14 C21 13, 24 13, 25 10 C28 11, 31 10, 34 7 C27 3, 21 6, 18 11 Z" fill="#27272A" opacity="0.72"/>' +
    '</svg>';

  var HEART_SVG =
    '<svg viewBox="0 0 20 20" width="13" height="13" aria-hidden="true">' +
    '<path d="M10 17 L8.7 15.8 C4.2 11.7 1.5 9.2 1.5 6.2 C1.5 3.7 3.4 1.8 5.9 1.8 C7.3 1.8 8.7 2.5 10 3.7 C11.3 2.5 12.7 1.8 14.1 1.8 C16.6 1.8 18.5 3.7 18.5 6.2 C18.5 9.2 15.8 11.7 11.3 15.8 Z" fill="#E11D48" opacity="0.45"/>' +
    '</svg>';

  function injectAmbientStyles() {
    if (document.getElementById('seasonal-ambient-styles')) return;
    var style = document.createElement('style');
    style.id = 'seasonal-ambient-styles';
    style.textContent =
      '@keyframes seasonal-fall {' +
      '  0% { transform: translate3d(0, -10vh, 0) rotate(0deg); opacity: 0; }' +
      '  10% { opacity: 0.85; }' +
      '  90% { opacity: 0.75; }' +
      '  100% { transform: translate3d(var(--drift, 24px), 108vh, 0) rotate(var(--rot, 180deg)); opacity: 0; }' +
      '}' +
      '@keyframes seasonal-bat-glide {' +
      '  0% { transform: translate3d(-8vw, 18px, 0) scaleY(1); opacity: 0; }' +
      '  12% { opacity: 0.75; }' +
      '  25% { transform: translate3d(22vw, -10px, 0) scaleY(0.75); }' +
      '  50% { transform: translate3d(52vw, 14px, 0) scaleY(1); }' +
      '  75% { transform: translate3d(80vw, -14px, 0) scaleY(0.75); }' +
      '  90% { opacity: 0.7; }' +
      '  100% { transform: translate3d(108vw, 6px, 0) scaleY(1); opacity: 0; }' +
      '}' +
      '@keyframes seasonal-firework-burst {' +
      '  0% { transform: scale(0.1); opacity: 0; }' +
      '  15% { opacity: 1; }' +
      '  65% { transform: scale(1); opacity: 0.9; }' +
      '  100% { transform: scale(1.25); opacity: 0; }' +
      '}' +
      '@keyframes seasonal-twinkle {' +
      '  0%, 100% { opacity: 0.15; transform: scale(0.8); }' +
      '  50% { opacity: 0.85; transform: scale(1.2); }' +
      '}' +
      '@keyframes seasonal-greeting-glow {' +
      '  0%, 100% { opacity: 0.92; }' +
      '  50% { opacity: 1; text-shadow: 0 0 12px rgba(172, 52, 0, 0.25); }' +
      '}' +
      '@media (prefers-reduced-motion: reduce) {' +
      '  [data-seasonal-stage] { display: none !important; }' +
      '}';
    document.head.appendChild(style);
  }

  function createFireworkBurst(xPct, yPct, color, delaySec) {
    var wrap = document.createElement('div');
    wrap.style.cssText =
      'position:absolute;left:' + xPct + '%;top:' + yPct + '%;width:90px;height:90px;' +
      'margin-left:-45px;margin-top:-45px;' +
      'animation:seasonal-firework-burst 2.6s ease-out ' + delaySec + 's infinite;';
    for (var s = 0; s < 12; s++) {
      var ray = document.createElement('span');
      var angle = s * 30;
      ray.style.cssText =
        'position:absolute;left:50%;top:50%;width:4px;height:4px;margin:-2px 0 0 -2px;' +
        'border-radius:9999px;background:' + color + ';' +
        'box-shadow:0 0 6px ' + color + ';' +
        'transform:rotate(' + angle + 'deg) translateY(-34px);';
      wrap.appendChild(ray);
    }
    return wrap;
  }

  function mountAmbientEffect(season) {
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    if (document.querySelector('[data-seasonal-stage]')) return;

    injectAmbientStyles();

    var stage = document.createElement('div');
    stage.setAttribute('data-seasonal-stage', season);
    stage.setAttribute('aria-hidden', 'true');
    stage.style.cssText = 'position:fixed;inset:0;pointer-events:none;overflow:hidden;z-index:40;';

    var i, el, left, dur, delay, drift;

    if (season === 'christmas') {
      for (i = 0; i < 24; i++) {
        el = document.createElement('span');
        left = ((i * 4.3 + (i % 3) * 2.1) % 98).toFixed(1);
        dur = (7 + (i % 5) * 1.8).toFixed(1);
        delay = (-(i * 0.7) % 8).toFixed(1);
        drift = ((i % 2 === 0 ? 1 : -1) * (14 + (i % 4) * 8)) + 'px';
        el.textContent = i % 3 === 0 ? '❄' : '•';
        el.style.cssText =
          'position:absolute;top:-24px;left:' + left + '%;' +
          'font-size:' + (i % 3 === 0 ? 14 : 10) + 'px;' +
          'color:' + (i % 2 === 0 ? '#93C5FD' : '#CBD5E1') + ';' +
          '--drift:' + drift + ';--rot:' + (i % 3 === 0 ? '180deg' : '0deg') + ';' +
          'animation:seasonal-fall ' + dur + 's linear ' + delay + 's infinite;';
        stage.appendChild(el);
      }
    } else if (season === 'new-year') {
      var bursts = [
        [14, 16, '#F59E0B', 0],
        [84, 18, '#7C3AED', 0.6],
        [52, 12, '#EC4899', 1.2],
        [28, 28, '#3B82F6', 1.7],
        [72, 26, '#F59E0B', 2.1],
        [90, 34, '#10B981', 0.9]
      ];
      for (i = 0; i < bursts.length; i++) {
        stage.appendChild(createFireworkBurst(bursts[i][0], bursts[i][1], bursts[i][2], bursts[i][3]));
      }
    } else if (season === 'halloween') {
      for (i = 0; i < 4; i++) {
        el = document.createElement('span');
        el.innerHTML = BAT_SVG;
        dur = (11 + i * 2.5).toFixed(1);
        delay = (-(i * 2.7)).toFixed(1);
        el.style.cssText =
          'position:absolute;top:' + (10 + i * 8) + '%;left:0;' +
          'animation:seasonal-bat-glide ' + dur + 's linear ' + delay + 's infinite;';
        stage.appendChild(el);
      }
    } else if (season === 'black-friday' || season === 'singles-day') {
      var colors = ['#420093', '#AC3400', '#F59E0B', '#18181B'];
      for (i = 0; i < 14; i++) {
        el = document.createElement('span');
        left = ((i * 6.8) % 96 + 2).toFixed(1);
        dur = (6.5 + (i % 4) * 1.5).toFixed(1);
        delay = (-(i * 0.9)).toFixed(1);
        drift = ((i % 2 === 0 ? 1 : -1) * 18) + 'px';
        el.style.cssText =
          'position:absolute;top:-16px;left:' + left + '%;' +
          'width:6px;height:6px;border-radius:1px;background:' + colors[i % colors.length] + ';' +
          '--drift:' + drift + ';--rot:240deg;' +
          'animation:seasonal-fall ' + dur + 's linear ' + delay + 's infinite;';
        stage.appendChild(el);
      }
    } else if (season === 'valentines') {
      for (i = 0; i < 10; i++) {
        el = document.createElement('span');
        el.innerHTML = HEART_SVG;
        left = ((i * 9.7 + 3) % 94).toFixed(1);
        dur = (9 + (i % 4) * 1.6).toFixed(1);
        delay = (-(i * 1.3)).toFixed(1);
        el.style.cssText =
          'position:absolute;top:-20px;left:' + left + '%;' +
          '--drift:16px;--rot:25deg;' +
          'animation:seasonal-fall ' + dur + 's linear ' + delay + 's infinite;';
        stage.appendChild(el);
      }
    } else if (season === 'star-wars-day') {
      for (i = 0; i < 14; i++) {
        el = document.createElement('span');
        el.textContent = '✦';
        el.style.cssText =
          'position:absolute;top:' + (4 + (i * 7) % 32) + '%;left:' + ((i * 7.1 + 3) % 95) + '%;' +
          'font-size:' + (8 + (i % 3) * 3) + 'px;color:#3B82F6;' +
          'animation:seasonal-twinkle ' + (2 + (i % 4) * 0.7) + 's ease-in-out ' + (-(i * 0.4)) + 's infinite;';
        stage.appendChild(el);
      }
    }

    if (stage.childNodes.length > 0) {
      document.body.appendChild(stage);
    }
  }

  function applySeasonalDecorations() {
    var season = resolveSeason(new Date());
    if (!season) return;

    var logoMarkup = LOGO_OVERLAYS[season];
    if (logoMarkup) {
      var logos = document.querySelectorAll('[data-seasonal-logo]');
      for (var i = 0; i < logos.length; i++) {
        var wrap = logos[i];
        if (!wrap.querySelector('[data-seasonal-overlay]')) {
          var span = document.createElement('span');
          span.setAttribute('data-seasonal-overlay', season);
          span.setAttribute('aria-hidden', 'true');
          span.style.pointerEvents = 'none';
          span.innerHTML = logoMarkup;
          wrap.appendChild(span);
        }
      }
    }

    var greetingCfg = GREETINGS[season];
    if (greetingCfg) {
      var slots = document.querySelectorAll('[data-seasonal-slot]');
      for (var j = 0; j < slots.length; j++) {
        var slot = slots[j];
        if (!slot.querySelector('[data-seasonal-greeting]')) {
          var el = document.createElement('p');
          el.setAttribute('data-seasonal-greeting', season);
          el.style.cssText =
            "font-family:'Playfair',Georgia,'Times New Roman',serif;" +
            'font-style:italic;font-weight:700;font-size:22px;line-height:1.25;' +
            'margin:0;letter-spacing:-0.01em;color:' + greetingCfg.color + ';' +
            (season === 'black-friday' ? 'animation:seasonal-greeting-glow 2.4s ease-in-out infinite;' : '');
          el.textContent = greetingCfg.text;
          slot.appendChild(el);
        }
      }
    }

    mountAmbientEffect(season);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', applySeasonalDecorations);
  } else {
    applySeasonalDecorations();
  }
})();
