# Biblioteca de componentes (tarefa 13.3)

Tarefa 13.3 de `TAREFAS02.md`. Proposta: `propostas/2026-12-24-redesign/componentes.png`. Desenho aprovado pelo usuário em 24/12/2026.

## Intenção

Achar um componente pelo ícone ou pela busca, em vez de ler uma lista de nomes.

## Abordagens

- **A, escolhida:** Label, Button e TextField juntos em "Basic Controls", como na proposta. Muda a categoria no registro do Core e o §7.4 dos requisitos. O `.pydeiform` não guarda a categoria, então nada muda nos arquivos.
- **B:** manter "Buttons" e "Inputs". Recusada: seriam quatro categorias, três com um único componente.

## Desenho

- **Título:** o painel passa a se chamar "Components", e a árvore, que tinha esse nome, "Component Tree".
- **Cartões** de 28 px, com o ícone ao lado do nome, dois por linha (o painel tem 220 px; os de 52 px, com o ícone em cima, ficaram grandes demais), com destaque ao passar o mouse. Arrastar funciona como antes.
- **Busca** enquanto se digita, pelo nome do componente ou da categoria, sem diferenciar maiúsculas. Com busca, as categorias aparecem abertas. Sem resultado, "No components found". Esc limpa.
- **Delete na busca** apaga só texto (`state.typing`), nunca o componente selecionado.
- **Categorias** recolhem com um clique no título. Começam abertas, e o estado vale até fechar o Studio.
- **Componentes novos** entram pelo registro. Os ícones ficam no Studio, porque o Core não conhece a interface, com um genérico para quem não tiver o seu.

## Fora do escopo

Componentes novos (0.4) e o menu "⋯" do topo da proposta, que ainda não teria itens.
