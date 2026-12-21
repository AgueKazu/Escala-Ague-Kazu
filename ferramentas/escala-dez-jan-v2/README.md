# Gerador da escala 5×2 de dezembro/2026 e janeiro/2027 (versão 2)

Gera Excel e Word em `escalas/2026-12_2027-01-v2/` (todos os setores) e em `por-setor/`.
Não faz parte do site: roda só no computador.

```bash
pip install ortools openpyxl python-docx
python3 ferramentas/escala-dez-jan-v2/gerar.py --recalcular
```

- `modelo.py`: equipe, horários e datas. **Para mudar uma regra, comece por aqui.**
- `otimizador.py`: escolhe folgas e dobras. `escala.json` guarda o resultado.
- `conferencia.py`: confere tudo de novo, separado do otimizador.
- `textos.py`, `exportar_excel.py`, `exportar_word.py`: descrição e arquivos.
