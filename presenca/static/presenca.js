const contador = document.querySelector("#presentes");
const lista = document.querySelector("#lista-alunos");

if (contador && lista) {
  let listaAtual = lista.innerHTML.trim();

  async function atualizarPresencas() {
    try {
      const resposta = await fetch(contador.dataset.url, { cache: "no-store" });
      if (!resposta.ok || resposta.redirected) return;
      const sala = await resposta.json();
      if (!sala.aberta) {
        window.location.reload();
        return;
      }
      if (contador.textContent !== String(sala.presentes)) {
        contador.textContent = String(sala.presentes);
      }
      const listaRecebida = sala.lista_html.trim();
      if (listaAtual !== listaRecebida) {
        lista.innerHTML = listaRecebida;
        listaAtual = listaRecebida;
      }
    } catch {
      // A próxima consulta recupera falhas temporárias de rede.
    } finally {
      window.setTimeout(atualizarPresencas, 2500);
    }
  }

  window.setTimeout(atualizarPresencas, 2500);
}
