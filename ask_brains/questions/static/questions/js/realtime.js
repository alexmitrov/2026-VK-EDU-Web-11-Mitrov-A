document.addEventListener('DOMContentLoaded', () => {
    const container = document.getElementById('answers');
    if (!container || !window.Centrifuge) return;

    const socketUrl = container.dataset.centrifugoUrl;
    const token = container.dataset.centrifugoToken;
    const channel = container.dataset.channel;
    const pageNumber = Number(container.dataset.pageNumber);
    if (!socketUrl || !token || !channel) return;

    const client = new Centrifuge(socketUrl, {token});
    const subscription = client.newSubscription(channel);

    subscription.on('publication', async (context) => {
        const answerId = context.data.answer_id;
        if (!answerId) return;

        if (pageNumber !== 1) {
            window.alert('Появился новый ответ. Перейдите на первую страницу, чтобы увидеть его.');
            return;
        }

        if (document.getElementById(`answer-${answerId}`)) return;

        const fragmentUrl = container.dataset.fragmentUrl.replace(/0\/$/, `${answerId}/`);
        try {
            const response = await fetch(fragmentUrl, {
                headers: {'X-Requested-With': 'XMLHttpRequest'},
            });
            if (!response.ok) return;
            const data = await response.json();

            const emptyMessage = document.getElementById('no-answers');
            if (emptyMessage) emptyMessage.remove();

            const template = document.createElement('template');
            template.innerHTML = data.html.trim();
            const answerElement = template.content.firstElementChild;
            const firstNonCorrect = container.querySelector('.card:not(.answer-correct)');
            if (firstNonCorrect) {
                container.insertBefore(answerElement, firstNonCorrect);
            } else {
                container.appendChild(answerElement);
            }
        } catch (error) {
            console.error('Не удалось добавить новый ответ:', error);
        }
    });

    subscription.on('error', (context) => console.error('Centrifugo subscription error:', context));
    client.on('connecting', (context) => console.debug('Centrifugo connecting:', context));
    client.on('connected', (context) => console.debug('Centrifugo connected:', context));
    client.on('disconnected', (context) => console.debug('Centrifugo disconnected:', context));

    subscription.subscribe();
    client.connect();

    window.addEventListener('beforeunload', () => {
        subscription.unsubscribe();
        client.disconnect();
    });
});
