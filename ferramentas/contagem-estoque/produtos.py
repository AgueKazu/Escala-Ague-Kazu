"""Lista sugerida de produtos por setor. Para mudar a lista, edite aqui e rode gerar.py.

Formato: setor -> categoria -> "produto|unidade".
Cada setor conta só o que está fisicamente nele.
"""

UNIDADES = ["kg", "g", "L", "ml", "un", "cx", "pct", "gf", "lt", "sc", "fd", "rl", "bdj", "mç"]

SETORES = {
    "Cozinha": {
        "Carnes e aves": ["Filé mignon|kg", "Contrafilé|kg", "Carne moída|kg", "Lombo suíno|kg", "Barriga de porco|kg",
                          "Peito de frango|kg", "Coxa e sobrecoxa de frango|kg"],
        "Peixes e frutos do mar": ["Salmão para cozinha|kg", "Tilápia|kg", "Camarão|kg", "Lula|kg", "Kani|kg"],
        "Congelados e massas": ["Guioza|un", "Harumaki (rolinho primavera)|un", "Macarrão yakisoba|kg", "Macarrão lámen|kg",
                                "Macarrão udon|kg", "Batata frita congelada|kg", "Edamame|kg"],
        "Verduras e legumes": ["Acelga|kg", "Repolho|kg", "Cenoura|kg", "Brócolis|kg", "Cebola|kg", "Cebolinha|mç",
                               "Pimentão|kg", "Abobrinha|kg", "Berinjela|kg", "Shimeji|kg", "Shiitake|kg",
                               "Broto de feijão|kg", "Alho|kg", "Gengibre|kg", "Batata|kg"],
        "Laticínios, ovos e tofu": ["Ovos|un", "Manteiga|kg", "Queijo|kg", "Creme de leite|L", "Leite|L", "Tofu|kg"],
        "Temperos e molhos em uso": ["Shoyu|L", "Saquê culinário|L", "Mirin|L", "Vinagre de arroz|L", "Óleo de gergelim|L",
                                     "Óleo de soja|L", "Missô|kg", "Hondashi|kg", "Molho tarê|L", "Molho tonkatsu|L",
                                     "Sal|kg", "Açúcar|kg", "Pimenta-do-reino|g", "Amido de milho|kg",
                                     "Farinha de trigo|kg", "Farinha panko|kg"],
    },
    "Estoque": {
        "Grãos e secos fechados": ["Arroz japonês|kg", "Arroz comum|kg", "Feijão|kg", "Açúcar|kg", "Sal|kg",
                                   "Farinha de trigo|kg", "Farinha panko|kg", "Farinha de tempurá|kg", "Amido de milho|kg",
                                   "Macarrão|kg", "Gergelim branco|kg", "Gergelim preto|kg", "Alga nori|pct", "Alga kombu|kg",
                                   "Alga wakame|kg", "Hondashi|kg"],
        "Óleos, molhos e conservas fechados": ["Óleo de soja|L", "Óleo de gergelim|L", "Azeite|L", "Shoyu|L",
                                               "Shoyu sachê|cx", "Vinagre de arroz|L", "Mirin|L", "Saquê culinário|L",
                                               "Missô|kg", "Molho tarê|L", "Maionese|kg", "Pimenta sriracha|un",
                                               "Wasabi em pó|kg", "Gengibre em conserva|kg"],
        "Bebidas fechadas": ["Refrigerante lata|un", "Água sem gás|un", "Água com gás|un", "Cerveja long neck|un",
                             "Cerveja 600 ml|un", "Saquê garrafa|gf"],
        "Embalagens e delivery": ["Hashi descartável|un", "Barca descartável|un", "Embalagem de sushi com tampa|un",
                                  "Embalagem de yakisoba|un", "Pote para molho com tampa|un", "Sacola de delivery|un",
                                  "Copo descartável|un", "Guardanapo|pct", "Canudo|pct", "Filme plástico|rl",
                                  "Papel-alumínio|rl", "Saco a vácuo|un", "Etiqueta de validade|rl", "Bobina de impressora|rl"],
        "Limpeza e higiene": ["Detergente|L", "Desengordurante|L", "Água sanitária|L", "Álcool 70%|L",
                              "Sanitizante de hortifrúti|kg", "Sabonete líquido|L", "Papel-toalha|pct", "Papel higiênico|rl",
                              "Esponja|un", "Pano multiuso|rl", "Saco de lixo|pct", "Luva descartável|cx",
                              "Touca descartável|pct", "Gás de cozinha (botijão)|un"],
    },
    "Bar": {
        "Cervejas e chope": ["Cerveja long neck|un", "Cerveja 600 ml|un", "Cerveja japonesa|un", "Cerveja sem álcool|un",
                             "Chope (barril)|L"],
        "Saquês e destilados": ["Saquê nacional|gf", "Saquê importado|gf", "Shochu|gf", "Cachaça|gf", "Vodca nacional|gf",
                                "Vodca importada|gf", "Gim|gf", "Rum|gf", "Tequila|gf", "Uísque|gf", "Licor|gf",
                                "Aperitivo bitter|gf", "Vermute|gf"],
        "Vinhos e espumantes": ["Vinho tinto|gf", "Vinho branco|gf", "Vinho rosé|gf", "Espumante|gf"],
        "Sem álcool": ["Refrigerante cola|un", "Refrigerante cola zero|un", "Refrigerante guaraná|un",
                       "Refrigerante guaraná zero|un", "Água sem gás|un", "Água com gás|un", "Água tônica|un",
                       "Energético|un", "Suco|L", "Chá verde|pct", "Chá gelado|un"],
        "Frutas e insumos de drinks": ["Limão|kg", "Laranja|kg", "Morango|kg", "Abacaxi|kg", "Maracujá|kg", "Kiwi|kg",
                                       "Lichia|kg", "Hortelã|mç", "Polpa de fruta|kg", "Xarope|gf", "Leite condensado|kg",
                                       "Açúcar|kg", "Gelo|kg"],
        "Café": ["Café em grão ou cápsula|kg", "Leite|L", "Açúcar sachê|cx", "Adoçante|cx"],
    },
    "Sushi": {
        "Peixes": ["Salmão inteiro|kg", "Salmão em filé|kg", "Atum|kg", "Peixe branco|kg", "Robalo|kg", "Enguia (unagi)|kg",
                   "Pele de salmão|kg"],
        "Frutos do mar e ovas": ["Camarão|kg", "Camarão ebi para sushi|un", "Polvo|kg", "Lula|kg", "Vieira|kg", "Kani|kg",
                                 "Ovas de salmão (ikura)|g", "Ovas masago ou tobiko|g"],
        "Arroz, algas e secos": ["Arroz japonês|kg", "Tempero para arroz (sushi-zu)|L", "Alga nori|pct",
                                 "Gergelim branco|kg", "Gergelim preto|kg", "Farinha panko|kg", "Farinha de tempurá|kg"],
        "Frios, verduras e frutas": ["Cream cheese|kg", "Pepino|kg", "Abacate|kg", "Manga|kg", "Morango|kg", "Nabo|kg",
                                     "Cenoura|kg", "Cebolinha|mç", "Couve|mç", "Shissô|mç", "Limão|kg", "Ovos|un"],
        "Molhos e acompanhamentos": ["Shoyu|L", "Molho tarê|L", "Molho ponzu|L", "Azeite trufado|ml", "Maionese|kg",
                                     "Pimenta sriracha|un", "Wasabi|kg", "Gengibre em conserva|kg"],
    },
    "Refeitório": {
        "Básicos": ["Arroz|kg", "Feijão|kg", "Macarrão|kg", "Molho de tomate|kg", "Farinha de mandioca|kg", "Óleo|L",
                    "Sal|kg", "Açúcar|kg", "Tempero pronto|kg"],
        "Carnes e ovos": ["Carne bovina|kg", "Frango|kg", "Carne suína|kg", "Linguiça|kg", "Ovos|un"],
        "Verduras, legumes e frutas": ["Alface|un", "Tomate|kg", "Cebola|kg", "Alho|kg", "Batata|kg", "Cenoura|kg",
                                       "Frutas da estação|kg"],
        "Café e lanche": ["Café em pó|kg", "Leite|L", "Pão|un", "Margarina|kg", "Biscoito|pct", "Suco|L", "Adoçante|un"],
        "Descartáveis e limpeza": ["Copo descartável|un", "Guardanapo|pct", "Filtro de café|cx", "Detergente|L",
                                   "Esponja|un"],
    },
}


def itens(setor):
    """Lista de (categoria, produto, unidade) na ordem da folha."""
    return [(cat, *p.split("|")) for cat, ps in SETORES[setor].items() for p in ps]
