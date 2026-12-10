# ADR 0041 — Motor de OCR: tesserocr e tessdata_best no pacote

- **Status:** aceita
- **Data:** 2026-12-10
- **Sessão:** S42a (decisão), S42e (empacotamento)

## Contexto

O Converter PDF para XLSX precisa ler PDF escaneado e imagem no computador do
usuário, no Windows e no Linux, com Python 3.15 e sem instalar nada à parte.

## Decisão

- Motor: `tesserocr`, cujo wheel `cp315` já traz a libtesseract, para Windows e
  Linux (`manylinux_2_28`, dentro do piso glibc 2.39).
- Modelo: `por.traineddata` do `tessdata_best` (~8 MB) dentro do pacote, em
  `src/xl_utils/ocr_data/`.
- Empacotamento: o modelo entra por `--add-data` em `xl_utils/ocr_data`, como o
  `configs/`. As bibliotecas vêm em `tesserocr.libs/`.
- Os dois scripts de build falham se faltar no bundle o modelo, o `tesserocr`,
  a biblioteca do Tesseract ou a do PDFium. No Linux, a libtesseract precisa
  resolver dentro do bundle, não a do sistema.

## Recusadas

RapidOCR (`onnxruntime` sem wheel `cp315`), EasyOCR (`torch`, 120 MB ou mais),
`pytesseract` (exige instalar o Tesseract à parte) e o OCR do Windows (não
existe no Linux).

## Consequências

- O AppImage foi de 85,7 para 97,6 MiB. O instalador Windows não foi medido.
- Linux conferido no Ubuntu 24.04 sem Tesseract: PDF escaneado e imagem
  fictícios viraram tabela.
- **O OCR no Windows não foi testado:** o dono não tem mais ambiente Windows. O
  CI só confere que os arquivos estão no bundle e que o app abre.
- Idioma único: português.
