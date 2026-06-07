// =====================================================
//  Cerebrum.IA — study.js  (v3)
//  • Renderiza HTML dos cards via data-html
//  • Botões Anki + slider 0-10
//  • Preview de intervalo REAL por score, incluindo:
//    – Simulação progressiva para cards novos (reps=0)
//    – Modificador de dificuldade por assunto (cluster IA)
// =====================================================

document.addEventListener('DOMContentLoaded', () => {

    // ─── Render HTML dos cards ───────────────────────────────────────
    const questionEl = document.getElementById('card-question');
    const answerEl   = document.getElementById('card-answer');
    if (questionEl?.dataset.html) questionEl.innerHTML = questionEl.dataset.html;
    if (answerEl?.dataset.html)   answerEl.innerHTML   = answerEl.dataset.html;

    // ─── Elementos UI ────────────────────────────────────────────────
    const revealBtn     = document.getElementById('reveal-btn');
    const divider       = document.getElementById('card-divider');
    const backSide      = document.getElementById('card-back-side');
    const feedbackPanel = document.getElementById('feedback-panel');
    const scoreSlider   = document.getElementById('score-slider');
    const scoreDisplay  = document.getElementById('feedback-number');
    const scoreDesc     = document.getElementById('feedback-desc');
    const submitBtn     = document.getElementById('submit-score-btn');
    const intervalText  = document.getElementById('interval-text');
    const ankiButtons   = document.querySelectorAll('.anki-btn');

    let revealTime    = null;
    let selectedScore = 5;

    // ─── Descrições 0-10 ─────────────────────────────────────────────
    const DESCRIPTIONS = {
        0:  "Esqueci totalmente (nenhuma recordação)",
        1:  "Recordação nula — errei por completo",
        2:  "Errei, mas reconheci a resposta ao ler",
        3:  "Recordação errada por muito pouco",
        4:  "Dificuldade extrema — hesitei muito",
        5:  "Esboço vago — muita dificuldade",
        6:  "Lembrei com alguma dificuldade",
        7:  "Lembrei com atenção leve",
        8:  "Recordação rápida e correta",
        9:  "Lembrei com muita facilidade",
        10: "Recordação instantânea — sem esforço"
    };

    // ─── SM-2 espelhado em JS ─────────────────────────────────────────
    // Espelha exatamente sm2.py — retorna intervalo em dias para um score.
    // Para cards NOVOS (reps=0), simula as 3 próximas repetições e
    // retorna o intervalo que o usuário "saltaria para" se mantiver o score.
    function calcSM2(score, reps, interval, ef) {
        const q     = score / 2.0;
        const newEf = Math.max(1.3, ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)));

        let newReps, newInterval;
        if (score >= 6) {
            newReps = reps + 1;
            if      (newReps === 1) newInterval = 1;
            else if (newReps === 2) newInterval = 6;
            else                    newInterval = Math.round(interval * ef);
        } else {
            newReps     = 0;
            newInterval = score <= 2 ? 0 : 1;  // 0 = "hoje", 1 = amanhã
        }

        return { reps: newReps, interval: Math.max(0, newInterval), ef: newEf };
    }

    // Aplica modificadores de IA (matéria + assunto) sobre um intervalo
    function aplicarModificadores(interval) {
        const modMateria = window.MOD_MATERIA  || 1.0;
        const modAssunto = window.MOD_ASSUNTO  || 1.0;
        const limite     = window.DAILY_LIMIT  || 30;
        let days = interval;

        // Combina o modificador por Matéria e por Assunto (mesmo cálculo do backend)
        const modCombinado = modMateria * modAssunto;
        if (modCombinado > 1.0 && days > 1) {
            days = Math.max(1, Math.round(days / modCombinado));
        }

        // Ajuste pelo limite diário (mesmo cálculo do backend)
        if (days > 1 && limite < 50) {
            const scale = Math.max(0.7, Math.min(1.0, limite / 50));
            days = Math.max(1, Math.round(days * scale));
        }

        return days;
    }

    // Estima o intervalo "útil" para mostrar ao usuário:
    // – Card NOVO (reps=0): simula até encontrar um intervalo > 1 dia (mostra a progressão real)
    // – Card em revisão: calcula diretamente
    function estimarIntervalo(score) {
        const reps     = window.CARD_REPS     ?? 0;
        const interval = window.CARD_INTERVAL ?? 0;
        const ef       = window.CARD_EF       ?? 2.5;

        if (score < 6) {
            // Falha: score 0-2 → hoje, score 3-5 → amanhã
            return score <= 2 ? 0 : 1;
        }

        // Sucesso: calcula próximo intervalo
        const r1 = calcSM2(score, reps, interval, ef);

        // Se é um card novo (reps=0), a 1ª revisão sempre retorna 1 dia.
        // Simula mais uma rodada para mostrar o intervalo "real" que viria depois.
        if (reps === 0) {
            const r2 = calcSM2(score, r1.reps, r1.interval, r1.ef);
            if (r2.interval > 1) {
                // Retorna o intervalo da 2ª repetição como "projeção"
                return aplicarModificadores(r2.interval);
            }
            // Se ainda é 1 (ambas as primeiras rodadas), usa 1
            return 1;
        }

        // Card já visto: intervalo direto
        return aplicarModificadores(r1.interval);
    }

    // Formata dias em texto legível
    function fmt(days) {
        if (days <= 0)  return 'Hoje mesmo';
        if (days === 1) return '1 dia';
        if (days < 7)   return `${days} dias`;
        if (days === 7) return '1 semana';
        if (days < 30)  return `${Math.round(days / 7)} semanas`;
        if (days < 60)  return '1 mês';
        if (days < 365) return `${Math.round(days / 30)} meses`;
        return `${+(days / 365).toFixed(1)} anos`;
    }

    // Tooltip para cards novos: explica a projeção
    function labelHint(reps) {
        return reps === 0 ? ' (projeção após 2ª revisão)' : '';
    }

    // ─── Atualizar preview do slider ─────────────────────────────────
    function updateScore(score) {
        score = parseInt(score, 10);
        selectedScore = score;

        if (scoreSlider)  scoreSlider.value         = score;
        if (scoreDisplay) scoreDisplay.textContent   = score;
        if (scoreDesc)    scoreDesc.textContent      = DESCRIPTIONS[score] || '';

        // Cor da nota
        const color =
            score < 4  ? 'var(--color-danger)'        :
            score < 6  ? 'var(--color-warning)'       :
            score < 8  ? 'var(--color-info)'           :
                         'var(--color-success-bright)';
        if (scoreDisplay) scoreDisplay.style.color = color;

        // Preview intervalo no slider
        const days = estimarIntervalo(score);
        const reps = window.CARD_REPS ?? 0;
        if (intervalText) {
            intervalText.textContent = fmt(days) + (reps === 0 && score >= 6 ? '*' : '');
        }

        // Destaque no botão correspondente
        ankiButtons.forEach(btn =>
            btn.classList.toggle('selected', parseInt(btn.dataset.score, 10) === score)
        );
    }

    // Atualiza labels dos botões Anki (calculados ao revelar a resposta)
    function atualizarLabelsAnki() {
        const mapa = [
            { id: 'lbl-again', score: 0  },
            { id: 'lbl-hard',  score: 3  },
            { id: 'lbl-good',  score: 7  },
            { id: 'lbl-easy',  score: 10 },
        ];
        const reps = window.CARD_REPS ?? 0;
        mapa.forEach(({ id, score }) => {
            const el = document.getElementById(id);
            if (!el) return;
            const days = estimarIntervalo(score);
            el.textContent = fmt(days) + (reps === 0 && score >= 6 ? '*' : '');
        });

        // Adiciona nota de rodapé se card é novo
        const note = document.getElementById('new-card-note');
        if (note) note.style.display = reps === 0 ? 'block' : 'none';
    }

    // ─── 1. Revelar resposta ──────────────────────────────────────────
    if (revealBtn) {
        revealBtn.addEventListener('click', () => {
            revealTime = Date.now();
            if (answerEl?.dataset.html) answerEl.innerHTML = answerEl.dataset.html;
            divider.style.display       = 'block';
            backSide.style.display      = 'block';
            feedbackPanel.style.display = 'block';
            revealBtn.style.display     = 'none';

            atualizarLabelsAnki();
            updateScore(5);
            scoreSlider?.focus();
        });
    }

    // ─── 2. Botões Anki — clique rápido ──────────────────────────────
    ankiButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const score = parseInt(btn.dataset.score, 10);
            updateScore(score);
            setTimeout(() => submitReview(score), 260);
        });
    });

    // ─── 3. Slider — preview em tempo real ───────────────────────────
    if (scoreSlider) {
        scoreSlider.addEventListener('input', e => updateScore(e.target.value));
    }

    // ─── 4. Submeter avaliação ────────────────────────────────────────
    function submitReview(score) {
        if (!revealTime) return;
        const elapsed = (Date.now() - revealTime) / 1000.0;

        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.innerHTML = 'Gravando na IA... <i class="fa-solid fa-spinner fa-spin"></i>';
        }
        ankiButtons.forEach(b => b.disabled = true);

        fetch(window.REVIEW_API_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                card_id: window.STUDY_CARD_ID,
                score,
                tempo_resposta: elapsed
            })
        })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                window.location.href = '/study';
            } else {
                alert('Erro: ' + (data.error || 'Erro desconhecido.'));
                resetUI();
            }
        })
        .catch(err => { console.error(err); alert('Erro de rede.'); resetUI(); });
    }

    function resetUI() {
        if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = 'Enviar Nota e Avançar <i class="fa-solid fa-paper-plane"></i>';
        }
        ankiButtons.forEach(b => b.disabled = false);
    }

    if (submitBtn) {
        submitBtn.addEventListener('click', () => submitReview(selectedScore));
    }
});
