const agenda = document.querySelector("#agenda-professor");
const botoes = Array.from(agenda.querySelectorAll("button[data-inicio]"), (botao) => ({
  botao,
  inicio: Date.parse(botao.dataset.inicio),
  fim: Date.parse(botao.dataset.fim),
}));

if (botoes.length) {
  const diferenca = Date.parse(agenda.dataset.agora) - Date.now();
  let recarregando = false;

  function atualizarBotoes() {
    const agora = Date.now() + diferenca;
    for (const { botao, inicio, fim } of botoes) {
      let texto = "Iniciar aula";
      if (agora < inicio) texto = "Aguardando horário";
      if (agora >= fim) {
        texto = "Horário encerrado";
        if (!recarregando) {
          recarregando = true;
          window.location.reload();
        }
      }

      botao.disabled = agora < inicio || agora >= fim;
      if (botao.textContent !== texto) botao.textContent = texto;
    }
  }

  atualizarBotoes();
  window.setInterval(atualizarBotoes, 1000);
  document.addEventListener("visibilitychange", atualizarBotoes);
}
