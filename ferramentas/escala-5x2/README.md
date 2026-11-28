# Gerador da escala 5×2 (dez/2026 e jan/2027)

Monta a escala dos 29 colaboradores por setor, de 30/11/2026 a 31/01/2027 (contínua
entre os dois meses), e gera Excel (15 abas), Word (12 páginas) e PDF em
`escalas/2026-12_2027-01/`. Não faz parte do site: roda só no computador.

```bash
pip install ortools openpyxl python-docx
python3 ferramentas/escala-5x2/gerar.py
```

- `modelo.py`: equipe, horários, datas especiais, restrições e decisões adotadas. **Para mudar uma regra, mexa aqui.**
- `otimizador.py`: monta folgas e dobras com o OR-Tools (regras obrigatórias fixas; preferências e metas por pontuação, na ordem de prioridade do pedido).
- `conferencia.py`: confere a escala pronta regra por regra (lista na aba 01 do Excel).
- `exportar_excel.py` e `exportar_word.py`: montam os arquivos.

Siglas: M manhã · N noite · S salão · D dobra · DOM domingo · CM/CN cobertura de turno (Pia) · F folga · FE fechado.
O PDF usa o LibreOffice (`soffice`).
