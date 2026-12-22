function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split(';') : [];
    for (const cookie of cookies) {
        const value = cookie.trim();
        if (value.startsWith(`${name}=`)) {
            return decodeURIComponent(value.slice(name.length + 1));
        }
    }
    return null;
}

async function sendForm(url, data) {
    const response = await fetch(url, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'),
            'X-Requested-With': 'XMLHttpRequest',
        },
        body: data,
    });
    const result = await response.json();
    if (!response.ok) {
        throw new Error(result.error || 'Не удалось выполнить запрос.');
    }
    return result;
}

document.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-vote-url]');
    if (!button || button.disabled) {
        return;
    }
    const container = button.closest('[data-rating]');
    const buttons = container.querySelectorAll('[data-vote-url]');
    buttons.forEach((item) => item.disabled = true);
    const data = new FormData();
    data.append('value', button.dataset.value);
    try {
        const result = await sendForm(button.dataset.voteUrl, data);
        container.querySelector('[data-rating-value]').textContent = result.rating;
        container.dataset.currentVote = result.vote;
        buttons.forEach((item) => {
            const value = Number(item.dataset.value);
            item.classList.toggle('is-selected', value === result.vote);
            item.title = value === result.vote
                ? (value === 1 ? 'Отменить лайк' : 'Отменить дизлайк')
                : (value === 1 ? 'Нравится' : 'Не нравится');
            item.disabled = false;
        });
    } catch (error) {
        buttons.forEach((item) => item.disabled = false);
        window.alert(error.message);
    }
});

document.addEventListener('change', async (event) => {
    const checkbox = event.target.closest('[data-correct-url]');
    if (!checkbox) {
        return;
    }
    checkbox.disabled = true;
    const data = new FormData();
    try {
        const result = await sendForm(checkbox.dataset.correctUrl, data);
        document.querySelectorAll('[data-correct-url]').forEach((item) => {
            item.checked = item === checkbox && result.is_correct;
            item.disabled = false;
            item.closest('.form-check').querySelector('label').classList.toggle('text-success', item.checked);
            item.closest('.form-check').querySelector('label').classList.toggle('fw-bold', item.checked);
        });
    } catch (error) {
        checkbox.checked = !checkbox.checked;
        checkbox.disabled = false;
        window.alert(error.message);
    }
});
