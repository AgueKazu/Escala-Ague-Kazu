"""Lista sugerida de produtos por setor. Para mudar a lista, edite aqui e rode gerar.py.

Formato: setor -> categoria -> "produto|un".
Cada setor conta só o que está fisicamente nele.
"""

UNIDADES = ["kg", "un"]

SETORES = {
    "Cozinha": {
        "Carnes e aves": ["Filé mignon|kg", "Contrafilé|kg", "Carne moída|kg", "Lombo suíno|kg", "Barriga de porco|kg",
                          "Peito de frango|kg", "Coxa e sobrecoxa de frango|kg"],
        "Peixes e frutos do mar": ["Salmão para cozinha|kg", "Tilápia|kg", "Camarão|kg", "Lula|kg", "Kani|kg"],
        "Congelados e massas": ["Guioza|un", "Harumaki (rolinho primavera)|un", "Macarrão yakisoba|kg", "Macarrão lámen|kg",
                                "Macarrão udon|kg", "Batata frita congelada|kg", "Edamame|kg"],
        "Verduras e legumes": ["Acelga|kg", "Repolho|kg", "Cenoura|kg", "Brócolis|kg", "Cebola|kg", "Cebolinha|un",
                               "Pimentão|kg", "Abobrinha|kg", "Berinjela|kg", "Shimeji|kg", "Shiitake|kg",
                               "Broto de feijão|kg", "Alho|kg", "Gengibre|kg", "Batata|kg"],
        "Laticínios, ovos e tofu": ["Ovos|un", "Manteiga|kg", "Queijo|kg", "Creme de leite|un", "Leite|un", "Tofu|kg"],
        "Temperos e molhos em uso": ["Shoyu|un", "Saquê culinário|un", "Mirin|un", "Vinagre de arroz|un", "Óleo de gergelim|un",
                                     "Óleo de soja|un", "Missô|kg", "Hondashi|kg", "Molho tarê|un", "Molho tonkatsu|un",
                                     "Sal|kg", "Açúcar|kg", "Pimenta-do-reino|kg", "Amido de milho|kg",
                                     "Farinha de trigo|kg", "Farinha panko|kg"],
    },
    "Estoque": {
        "Grãos e secos fechados": ["Arroz japonês|kg", "Arroz comum|kg", "Feijão|kg", "Açúcar|kg", "Sal|kg",
                                   "Farinha de trigo|kg", "Farinha panko|kg", "Farinha de tempurá|kg", "Amido de milho|kg",
                                   "Macarrão|kg", "Gergelim branco|kg", "Gergelim preto|kg", "Alga nori|un", "Alga kombu|kg",
                                   "Alga wakame|kg", "Hondashi|kg"],
        "Óleos, molhos e conservas fechados": ["Óleo de soja|un", "Óleo de gergelim|un", "Azeite|un", "Shoyu|un",
                                               "Shoyu sachê|un", "Vinagre de arroz|un", "Mirin|un", "Saquê culinário|un",
                                               "Missô|kg", "Molho tarê|un", "Maionese|kg", "Pimenta sriracha|un",
                                               "Wasabi em pó|kg", "Gengibre em conserva|kg"],
        "Bebidas fechadas": ["Refrigerante lata|un", "Água sem gás|un", "Água com gás|un", "Cerveja long neck|un",
                             "Cerveja 600 ml|un", "Saquê garrafa|un"],
        "Embalagens e delivery": ["Hashi descartável|un", "Barca descartável|un", "Embalagem de sushi com tampa|un",
                                  "Embalagem de yakisoba|un", "Pote para molho com tampa|un", "Sacola de delivery|un",
                                  "Copo descartável|un", "Guardanapo|un", "Canudo|un", "Filme plástico|un",
                                  "Papel-alumínio|un", "Saco a vácuo|un", "Etiqueta de validade|un", "Bobina de impressora|un"],
        "Limpeza e higiene": ["Detergente|un", "Desengordurante|un", "Água sanitária|un", "Álcool 70%|un",
                              "Sanitizante de hortifrúti|kg", "Sabonete líquido|un", "Papel-toalha|un", "Papel higiênico|un",
                              "Esponja|un", "Pano multiuso|un", "Saco de lixo|un", "Luva descartável|un",
                              "Touca descartável|un", "Gás de cozinha (botijão)|un"],
    },
    "Bar": {
        "Cervejas e chope": ["Cerveja long neck|un", "Cerveja 600 ml|un", "Cerveja japonesa|un", "Cerveja sem álcool|un",
                             "Chope (barril)|un"],
        "Saquês e destilados": ["Saquê nacional|un", "Saquê importado|un", "Shochu|un", "Cachaça|un", "Vodca nacional|un",
                                "Vodca importada|un", "Gim|un", "Rum|un", "Tequila|un", "Uísque|un", "Licor|un",
                                "Aperitivo bitter|un", "Vermute|un"],
        "Vinhos e espumantes": ["Vinho tinto|un", "Vinho branco|un", "Vinho rosé|un", "Espumante|un"],
        "Sem álcool": ["Refrigerante cola|un", "Refrigerante cola zero|un", "Refrigerante guaraná|un",
                       "Refrigerante guaraná zero|un", "Água sem gás|un", "Água com gás|un", "Água tônica|un",
                       "Energético|un", "Suco|un", "Chá verde|un", "Chá gelado|un"],
        "Frutas e insumos de drinks": ["Limão|kg", "Laranja|kg", "Morango|kg", "Abacaxi|kg", "Maracujá|kg", "Kiwi|kg",
                                       "Lichia|kg", "Hortelã|un", "Polpa de fruta|kg", "Xarope|un", "Leite condensado|kg",
                                       "Açúcar|kg", "Gelo|kg"],
        "Café": ["Café em grão ou cápsula|kg", "Leite|un", "Açúcar sachê|un", "Adoçante|un"],
    },
    "Sushi": {
        "Peixes": ["Salmão inteiro|kg", "Salmão em filé|kg", "Atum|kg", "Peixe branco|kg", "Robalo|kg", "Enguia (unagi)|kg",
                   "Pele de salmão|kg"],
        "Frutos do mar e ovas": ["Camarão|kg", "Camarão ebi para sushi|un", "Polvo|kg", "Lula|kg", "Vieira|kg", "Kani|kg",
                                 "Ovas de salmão (ikura)|kg", "Ovas masago ou tobiko|kg"],
        "Arroz, algas e secos": ["Arroz japonês|kg", "Tempero para arroz (sushi-zu)|un", "Alga nori|un",
                                 "Gergelim branco|kg", "Gergelim preto|kg", "Farinha panko|kg", "Farinha de tempurá|kg"],
        "Frios, verduras e frutas": ["Cream cheese|kg", "Pepino|kg", "Abacate|kg", "Manga|kg", "Morango|kg", "Nabo|kg",
                                     "Cenoura|kg", "Cebolinha|un", "Couve|un", "Shissô|un", "Limão|kg", "Ovos|un"],
        "Molhos e acompanhamentos": ["Shoyu|un", "Molho tarê|un", "Molho ponzu|un", "Azeite trufado|un", "Maionese|kg",
                                     "Pimenta sriracha|un", "Wasabi|kg", "Gengibre em conserva|kg"],
    },
    "Refeitório": {
        "Básicos": ["Arroz|kg", "Feijão|kg", "Macarrão|kg", "Molho de tomate|kg", "Farinha de mandioca|kg", "Óleo|un",
                    "Sal|kg", "Açúcar|kg", "Tempero pronto|kg"],
        "Carnes e ovos": ["Carne bovina|kg", "Frango|kg", "Carne suína|kg", "Linguiça|kg", "Ovos|un"],
        "Verduras, legumes e frutas": ["Alface|un", "Tomate|kg", "Cebola|kg", "Alho|kg", "Batata|kg", "Cenoura|kg",
                                       "Frutas da estação|kg"],
        "Café e lanche": ["Café em pó|kg", "Leite|un", "Pão|un", "Margarina|kg", "Biscoito|un", "Suco|un", "Adoçante|un"],
        "Descartáveis e limpeza": ["Copo descartável|un", "Guardanapo|un", "Filtro de café|un", "Detergente|un",
                                   "Esponja|un"],
    },
}


def itens(setor):
    """Lista de (categoria, produto, unidade) na ordem da folha."""
    return [(cat, *p.split("|")) for cat, ps in SETORES[setor].items() for p in ps]
