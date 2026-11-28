# Gerador da escala 5×2 (dez/2026 e jan/2027)

Monta a escala dos 29 colaboradores por setor e gera Excel (15 abas), Word (12 páginas)
e PDF em `escalas/2026-12_2027-01/`. Não faz parte do site: roda só no computador.

```bash
python3 ferramentas/escala-5x2/gerar.py
```

- `modelo.py`: equipe, horários, datas especiais e restrições de cada pessoa. **Para mudar uma regra, mexa aqui.**
- `otimizador.py`: escolhe as folgas (busca local) e distribui as dobras.
- `conferencia.py`: confere a escala pronta regra por regra (lista na aba 01 do Excel).
- `siglas.py`: siglas da escala (M, N, S, D, DOM, CM, CN, F, FE), horários e horas.
- `exportar_excel.py`: planilha com colaboradores na horizontal, datas na vertical, fórmulas,
  listas suspensas, cores automáticas, controles diários e resumo.
- `exportar_word.py`: um setor por página, A4 deitado, para imprimir.
- `gerar.py`: junta tudo; aqui ficam as premissas adotadas (aba 01 do Excel).

Precisa de Python 3 com `openpyxl` e `python-docx`. O PDF usa o LibreOffice.
