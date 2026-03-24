/**
 * HistoryPanel - Painel de histórico de operações
 */
class HistoryPanel {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.onGoto = null; // callback(index)
    }

    update(history) {
        if (!history || history.length === 0) {
            this.container.innerHTML = '<p class="empty-msg">Nenhuma operação realizada</p>';
            return;
        }

        this.container.innerHTML = '';
        const currentIndex = history.length - 1;

        history.forEach((entry, i) => {
            const item = document.createElement('div');
            item.className = 'history-item' + (i === currentIndex ? ' active' : '');
            item.innerHTML = `
                <span class="hist-num">${i}</span>
                <span>${entry.display_name}</span>
            `;
            item.addEventListener('click', () => {
                if (this.onGoto) this.onGoto(i);
            });
            this.container.appendChild(item);
        });

        // Scroll to bottom
        this.container.scrollTop = this.container.scrollHeight;
    }
}
