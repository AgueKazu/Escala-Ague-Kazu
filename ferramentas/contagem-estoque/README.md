# Contagem de estoque de fim de ano

Gera em `contagens/2026-12/` um Excel geral (resumo e uma aba por setor) e uma folha em Word
por setor para contar à mão. Não faz parte do site: roda só no computador.

```bash
pip install xlsxwriter python-docx
python3 ferramentas/contagem-estoque/gerar.py
```

- `produtos.py`: lista de produtos por setor. **Para mudar a lista, comece por aqui.**
- `gerar.py`: data da contagem e montagem dos arquivos.

Atenção: rodar de novo cria os arquivos em branco. Não rode por cima de um Excel já preenchido.
