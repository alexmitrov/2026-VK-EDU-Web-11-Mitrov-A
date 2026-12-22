document.addEventListener('DOMContentLoaded', () => {
    const input = document.getElementById('search-input');
    const box = document.getElementById('search-suggestions');
    if (!input || !box) return;

    let timer = null;
    let controller = null;

    function hideSuggestions() {
        box.classList.add('d-none');
        box.replaceChildren();
    }

    input.addEventListener('input', () => {
        clearTimeout(timer);
        if (controller) controller.abort();

        const query = input.value.trim();
        if (query.length < 2) {
            hideSuggestions();
            return;
        }

        timer = setTimeout(async () => {
            controller = new AbortController();
            try {
                const response = await fetch(`/search/suggest/?q=${encodeURIComponent(query)}`, {
                    headers: {'X-Requested-With': 'XMLHttpRequest'},
                    signal: controller.signal,
                });
                if (!response.ok) throw new Error('Ошибка поиска');
                const data = await response.json();
                box.replaceChildren();

                for (const item of data.results) {
                    const link = document.createElement('a');
                    link.href = item.url;
                    link.textContent = item.title;
                    box.appendChild(link);
                }

                if (data.results.length === 0) {
                    const empty = document.createElement('div');
                    empty.className = 'px-3 py-2 text-muted small';
                    empty.textContent = 'Ничего не найдено';
                    box.appendChild(empty);
                }
                box.classList.remove('d-none');
            } catch (error) {
                if (error.name !== 'AbortError') hideSuggestions();
            }
        }, 350);
    });

    document.addEventListener('click', (event) => {
        if (!box.contains(event.target) && event.target !== input) hideSuggestions();
    });

    input.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') hideSuggestions();
    });
});
