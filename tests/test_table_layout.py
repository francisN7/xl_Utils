"""Testes do layout de tabela com palavras falsas (sem OCR nem imagem)."""

from xl_utils.core.table.layout import (
    drop_excel_band,
    grid_table,
    implicit_bounds,
    join_cell,
    position_table,
    text_only,
)
from xl_utils.core.table.words import Word

H = 10.0


def _w(text: str, x0: float, cy: float, width: float = 30.0) -> Word:
    return Word(x0, cy - H / 2, x0 + width, cy + H / 2, text)


def test_junta_sem_espaco_so_com_uma_palavra_encostada() -> None:
    words = [_w("PROCEDIMENT", 60, 5, 40), _w("o", 5, 25, 6)]
    assert join_cell(words, 100, H) == "PROCEDIMENTO"  # herda a caixa alta


def test_continuacao_minuscula_nao_vira_maiuscula() -> None:
    words = [_w("procediment", 60, 5, 40), _w("(o)", 5, 25, 12)]
    assert join_cell(words, 100, H) == "procedimento"


def test_duas_palavras_na_linha_nao_juntam() -> None:
    words = [_w("DE", 10, 5, 20), _w("PROCEDIMENT", 60, 5, 40), _w("O", 5, 25, 6)]
    assert join_cell(words, 100, H) == "DE PROCEDIMENT O"


def test_palavra_longe_da_borda_nao_junta() -> None:
    words = [_w("Rua", 5, 5, 20), _w("Alfa", 5, 25, 20)]
    assert join_cell(words, 100, H) == "Rua Alfa"


def test_tracos_soltos_do_ocr_saem() -> None:
    words = [_w("—", 5, 5, 6), _w("|", 20, 5, 4), _w("Maria", 30, 5, 30)]
    assert join_cell(words, 100, H) == "Maria"


def test_faixa_e_coluna_do_excel_somem() -> None:
    rows = [
        ["", "A", "B", "C"],
        ["1", "x", "y", "z"],
        ["2", "p", "q", "r"],
        ["3", "m", "n", "o"],
    ]
    assert drop_excel_band(rows) == [["x", "y", "z"], ["p", "q", "r"], ["m", "n", "o"]]


def test_tabela_sem_faixa_do_excel_fica_igual() -> None:
    rows = [["Nome", "Cidade", "UF"], ["Ana", "Rio", "RJ"], ["Bia", "Sao Paulo", "SP"]]
    assert drop_excel_band(rows) == rows


def test_grade_poe_cada_palavra_na_celula_do_centro_e_manda_titulo_para_fora() -> None:
    ys, xs = [20.0, 40.0, 60.0], [0.0, 100.0, 200.0]
    words = [
        _w("RELATORIO", 5, 5, 80),
        _w("Nome", 5, 30),
        _w("Cidade", 105, 30),
        _w("Ana", 5, 50),
        _w("Rio", 105, 50),
    ]
    table = grid_table(ys, xs, words)
    assert table is not None
    assert table.rows == [["Nome", "Cidade"], ["Ana", "Rio"]]
    assert [line.text for line in table.outside] == ["RELATORIO"]
    assert table.mode == "grade"
    assert (table.top, table.bottom) == (20.0, 60.0)


def test_grade_com_menos_de_duas_linhas_devolve_none() -> None:
    assert grid_table([0.0], [0.0, 10.0], []) is None


def test_borda_implicita_so_quando_ha_texto_cortado_e_folga_pequena() -> None:
    words = [_w("a", 0, 5, 6)]  # centro em x=3, antes da primeira linha (x=10)
    assert implicit_bounds([10.0, 60.0, 110.0], words, "x", 200) == [
        0.0,
        10.0,
        60.0,
        110.0,
    ]
    assert implicit_bounds([80.0, 130.0, 180.0], words, "x", 200) == [
        80.0,
        130.0,
        180.0,
    ]


def _position_words() -> list[Word]:
    cols = [0.0, 100.0, 200.0]
    rows = [
        ("Nome", "Cidade", "UF"),
        ("Ana", "Rio", "RJ"),
        ("Bia", "Sao", "SP"),
    ]
    words = [
        _w(text, x, 25 + 20 * r)
        for r, row in enumerate(rows)
        for text, x in zip(row, cols, strict=True)
    ]
    words.append(_w("Paulo", 100, 73))  # continuação: 1ª coluna vazia
    words.append(_w("TITULO", 0, -10))
    return words


def test_posicao_acha_colunas_junta_continuacao_e_isola_titulo() -> None:
    table = position_table(_position_words())
    assert table is not None
    assert table.mode == "posicao"
    assert table.rows == [
        ["Nome", "Cidade", "UF"],
        ["Ana", "Rio", "RJ"],
        ["Bia", "Sao Paulo", "SP"],
    ]
    assert [line.text for line in table.outside] == ["TITULO"]


def test_posicao_com_uma_linha_devolve_none() -> None:
    assert position_table([_w("a", 0, 5), _w("b", 100, 5)]) is None


def test_pagina_sem_tabela_guarda_o_texto_fora() -> None:
    table = text_only([_w("Aviso", 10, 5), _w("geral", 50, 5), _w("fim", 10, 60)])
    assert table.rows == []
    assert [line.text for line in table.outside] == ["Aviso geral", "fim"]
    assert (table.top, table.bottom) == (0.0, 0.0)
