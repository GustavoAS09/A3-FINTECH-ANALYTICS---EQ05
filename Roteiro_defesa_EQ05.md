# Roteiro de defesa oral (5 a 7 minutos) — EQ05

**1. Introdução (40 s)**
Nosso objetivo foi construir um pipeline de análise de dados para identificar sinais de risco em quatro frentes: segurança dos dispositivos, integridade cadastral, comportamento estatístico e relações em grafo. Usamos a semente oficial EQ05, 4050369553.

**2. Etapa 1 (1 min)**
Na auditoria de bits, isolamos os quatro bits inferiores com AND 0x0F. Com XOR, comparamos o nibble com a referência 0x01. Quatro sessões ficaram conformes e 91 apresentaram divergência. O agrupamento de dispositivos por contas distintas não encontrou dispositivo compartilhado.

**3. Etapa 2 (1 min 20 s)**
Com INNER JOIN obtivemos 1.455 operações de remetentes cadastrados; LEFT JOIN preservou as 1.500 operações. A análise de contas fora do cadastro encontrou 8 contas fantasma e 45 transações irregulares, totalizando R$ 101.663,46. Nos conjuntos, 20 contas cadastradas não enviaram transações e 8 remetentes não cadastrados; a diferença simétrica tem 28 elementos e a identidade foi verificada.

**4. Etapa 3 (1 min 20 s)**
As quatro dimensões geram 96 perfis possíveis; 26 não apareceram. A maior probabilidade condicional de alerta foi no perfil Madrugada/PJ_Corporate, 53,33%. A região Sul apresentou a maior diferença absoluta entre média e mediana, indicando maior influência potencial de valores extremos sobre a média.

**5. Etapa 4 (1 min 20 s)**
Construímos a matriz de adjacência do núcleo de dez contas. Encontramos duas auto-transferências, dois pares recíprocos e um ciclo direcionado de três contas. A visualização permite destacar as relações suspeitas.

**6. Conclusão (40 s)**
Os resultados são indicadores que combinados apoiam a investigação antifraude, mas não provam fraude isoladamente. O código e o notebook reproduzem as análises a partir dos CSVs gerados.

**Perguntas que podem surgir**
- AND 0x0F: elimina bits superiores e preserva os quatro inferiores.
- XOR: retorna 1 nos bits divergentes e 0 nos iguais.
- INNER vs LEFT JOIN: filtragem de correspondências vs preservação de todas as linhas da tabela à esquerda.
- Diferença simétrica: elementos presentes em um conjunto ou outro, mas não em ambos.
- Matriz de adjacência: representação booleana de arestas direcionadas.
- Codd: no guia não há fórmula; explicamos a proxy |média−mediana| adotada.
