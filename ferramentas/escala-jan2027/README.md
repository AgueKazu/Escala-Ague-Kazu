# Gerador da escala 5×2 de janeiro/2027

Monta a escala por setor (Bar, Sushi, Salão, Cozinha, Pia e Refeitório) e gera Excel e Word em
`escalas/2027-01/` (todos os setores juntos) e em `escalas/2027-01/por-setor/` (um Excel e um Word por setor). Não faz parte do site: roda só no computador.

```bash
pip install ortools openpyxl python-docx
python3 ferramentas/escala-jan2027/gerar.py
```

- `modelo.py`: equipe, horários, datas especiais e regras. **Para mudar uma regra, mexa aqui.**
- `otimizador.py`: escolhe folgas e dobras (OR-Tools CP-SAT).
- `conferencia.py`: confere a escala pronta regra por regra.
- `exportar.py`: monta o Excel e o Word (cores: datas cinza, folga vermelha, feriado verde, dobra laranja, domingo rosa).
