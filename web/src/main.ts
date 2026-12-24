// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Entrada da interface. O estilo global vem primeiro, para a página já nascer na cor da folha; depois a aplicação
// entra no body e a janela fica sabendo que pode tirar a tela de abertura (fora da janela, o aviso não faz nada).
import './global.css';
import { mount } from 'svelte';
import App from './App.svelte';
import { avisarQuePintou } from './abertura.ts';

function iniciar() {
  try {
    return mount(App, { target: document.body });
  } catch {
    // O próprio Svelte pode ter falhado. A mensagem independe dele e não expõe o conteúdo da folha.
    const aviso = document.createElement('main');
    aviso.className = 'falha-abertura';
    aviso.setAttribute('role', 'alert');
    const titulo = document.createElement('h1');
    titulo.textContent = 'Não foi possível abrir o MC Livre';
    const ajuda = document.createElement('p');
    ajuda.textContent = 'Se o problema continuar, feche o programa e abra de novo.';
    const tentar = document.createElement('button');
    tentar.type = 'button';
    tentar.textContent = 'Tentar novamente';
    tentar.addEventListener('click', () => location.reload());
    aviso.append(titulo, ajuda, tentar);
    document.body.replaceChildren(aviso);
    return null;
  } finally {
    avisarQuePintou();
  }
}

export default iniciar();
