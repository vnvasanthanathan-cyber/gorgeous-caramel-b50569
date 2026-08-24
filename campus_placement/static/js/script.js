// Campus Placement Management System - shared client-side behavior

document.addEventListener('DOMContentLoaded', function () {
    initSidebarToggle();
    initPasswordToggles();
    initModals();
    initConfirmForms();
    initClientSideSearch();
});

function initSidebarToggle() {
    var toggle = document.getElementById('sidebarToggle');
    var sidebar = document.querySelector('.sidebar');
    if (!toggle || !sidebar) return;
    toggle.addEventListener('click', function () {
        sidebar.classList.toggle('open');
    });
    document.addEventListener('click', function (e) {
        if (sidebar.classList.contains('open') && !sidebar.contains(e.target) && e.target !== toggle) {
            sidebar.classList.remove('open');
        }
    });
}

function initPasswordToggles() {
    document.querySelectorAll('.toggle-password').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var targetId = btn.getAttribute('data-target');
            var input = document.getElementById(targetId);
            if (!input) return;
            var isHidden = input.type === 'password';
            input.type = isHidden ? 'text' : 'password';
            btn.textContent = isHidden ? 'Hide' : 'Show';
        });
    });
}

function initModals() {
    document.querySelectorAll('[data-modal-target]').forEach(function (trigger) {
        trigger.addEventListener('click', function () {
            var modal = document.getElementById(trigger.getAttribute('data-modal-target'));
            if (modal) modal.classList.add('open');
        });
    });
    document.querySelectorAll('.modal').forEach(function (modal) {
        modal.addEventListener('click', function (e) {
            if (e.target === modal) modal.classList.remove('open');
        });
    });
    document.querySelectorAll('[data-modal-close]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var modal = btn.closest('.modal');
            if (modal) modal.classList.remove('open');
        });
    });
    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') {
            document.querySelectorAll('.modal.open').forEach(function (m) { m.classList.remove('open'); });
        }
    });
}

function initConfirmForms() {
    document.querySelectorAll('form[data-confirm]').forEach(function (form) {
        form.addEventListener('submit', function (e) {
            if (!confirm(form.getAttribute('data-confirm'))) {
                e.preventDefault();
            }
        });
    });
}

// Live client-side filtering as a convenience on top of server-side search/filter forms.
function initClientSideSearch() {
    document.querySelectorAll('.search-bar input[name="q"]').forEach(function (input) {
        var grid = document.querySelector('.company-grid, .job-grid');
        var table = document.querySelector('.data-table');
        input.addEventListener('input', function () {
            var value = input.value.toLowerCase();
            if (grid) {
                grid.querySelectorAll(':scope > .company-card, :scope > .job-card').forEach(function (card) {
                    card.style.display = card.textContent.toLowerCase().includes(value) ? '' : 'none';
                });
            } else if (table) {
                table.querySelectorAll('tbody tr').forEach(function (row) {
                    row.style.display = row.textContent.toLowerCase().includes(value) ? '' : 'none';
                });
            }
        });
    });
}
