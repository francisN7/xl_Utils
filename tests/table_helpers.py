"""Tabela fictícia desenhada com Pillow (sem fonte do sistema, sem dados reais)."""

from PIL import Image, ImageDraw, ImageFont

COL_WIDTH = 300
LINE_HEIGHT = 36
PAD = 14
MARGIN = 40

ROWS = [
    ["Nome", "Cidade", "Valor", "Situacao"],
    ["Ana Souza", "Rio Claro", "1500", "Ativo"],
    ["Bruno Lima", "Campinas", "320", "Pendente"],
    ["Carla Dias", "Santos", "87", "Encerrado"],
]


def draw_table(
    rows: list[list[str]], *, borders: bool, size: int = 22, tilt: float = 0.0
) -> Image.Image:
    """Desenha a tabela; ``\\n`` na célula são linhas dela; ``tilt`` gira em graus."""
    font = ImageFont.load_default(size=size)
    heights = [
        max(cell.count("\n") + 1 for cell in row) * LINE_HEIGHT + 2 * PAD
        for row in rows
    ]
    width = MARGIN * 2 + COL_WIDTH * len(rows[0])
    image = Image.new("RGB", (width, MARGIN * 2 + sum(heights)), "white")
    draw = ImageDraw.Draw(image)
    top = MARGIN
    for row, height in zip(rows, heights, strict=True):
        for c, cell in enumerate(row):
            for n, line in enumerate(cell.split("\n")):
                x = MARGIN + c * COL_WIDTH + PAD
                draw.text(
                    (x, top + PAD + n * LINE_HEIGHT), line, font=font, fill="black"
                )
        top += height
    if borders:
        right = MARGIN + COL_WIDTH * len(rows[0])
        y = MARGIN
        for height in [0, *heights]:
            y += height
            draw.line([(MARGIN, y), (right, y)], fill="black", width=2)
        bottom = MARGIN + sum(heights)
        for c in range(len(rows[0]) + 1):
            x = MARGIN + c * COL_WIDTH
            draw.line([(x, MARGIN), (x, bottom)], fill="black", width=2)
    if tilt:
        image = image.rotate(tilt, fillcolor="white", resample=Image.Resampling.BICUBIC)
    return image
