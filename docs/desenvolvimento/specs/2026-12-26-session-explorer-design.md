# Sessão, janelas, Explorer e abas (0.4, tarefa 15, parte 2)

**Objetivo:** o Studio reabre como foi deixado, e o Explorer mostra o que está no disco e move arquivos.

## Decisões

1. **Abas.** A preferência `tabs:<projeto>` guarda as abas do projeto, quais são de prévia e a ativa. É gravada a cada mudança, então uma queda não perde a lista. Arquivos que sumiram e bibliotecas de fora do projeto não voltam.
2. **Janelas.** `window:main` e `window:designer` guardam posição, tamanho e maximizado, iguais para todos os projetos. O tamanho guardado é sempre o de antes de maximizar. Se a barra de título não ficaria em nenhum monitor, vale o padrão.
3. **Abrir maximizado.** Maximizar logo na abertura é desfeito pelo cliente cerca de 40 ms depois (3 de 3 testes). Definir posição e tamanho no mesmo passo evita isso (3 de 3). Por isso a principal sempre define a posição, mesmo na primeira vez.
4. **Mudanças de fora.** O Explorer relê a pasta quando a janela principal ganha foco e quando o app termina, e só se redesenha se algo mudou. Sem vigiar o disco.
5. **Mover.** Arrastar uma linha para uma pasta, para um arquivo (vai para a pasta dele) ou para o espaço vazio (raiz). Pergunta antes. O formulário move os três arquivos ou nenhum. Os imports não são alterados, e a pergunta avisa.
6. **"(deleted)".** A marca sai quando o arquivo volta, mesmo com a mesma data.
7. **Prévia.** Antes de trocar a aba de prévia, o Studio compara o texto do editor com o do disco; se forem diferentes, a aba é fixada.

## Alternativas descartadas

- Vigiar a pasta com `watchdog` ou de tempos em tempos: mais uma dependência ou leitura constante, para um caso que o foco já cobre.
- Atualizar os imports ao mover: precisa resolver imports relativos e de pacote; fica como pendência, junto com o renomear pastas.

## Fora desta parte

- Posição do cursor e da rolagem de cada aba.
- Mover pelo teclado.
