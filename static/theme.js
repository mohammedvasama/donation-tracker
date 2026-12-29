// Theme Management Script for Donation Tracker (Light / Dark Mode)

(function () {
  // Apply saved theme immediately on script evaluation to avoid flash of light/dark theme
  const saved = localStorage.getItem('dt_theme') || 'light';
  if (saved === 'dark') {
    document.documentElement.classList.add('dark');
  } else {
    document.documentElement.classList.remove('dark');
  }
})();

function updateThemeUI() {
  const isDark = document.documentElement.classList.contains('dark');
  const icons = document.querySelectorAll('.theme-toggle-icon');
  const labels = document.querySelectorAll('.theme-toggle-label');

  icons.forEach(icon => {
    if (isDark) {
      icon.className = 'fa-solid fa-sun text-amber-400 theme-toggle-icon';
    } else {
      icon.className = 'fa-solid fa-moon text-slate-600 theme-toggle-icon';
    }
  });

  labels.forEach(label => {
    label.innerText = isDark ? 'Light' : 'Dark';
  });
}

function toggleTheme() {
  const isDark = document.documentElement.classList.contains('dark');
  if (isDark) {
    document.documentElement.classList.remove('dark');
    localStorage.setItem('dt_theme', 'light');
  } else {
    document.documentElement.classList.add('dark');
    localStorage.setItem('dt_theme', 'dark');
  }
  updateThemeUI();
}

window.addEventListener('DOMContentLoaded', () => {
  updateThemeUI();
});
