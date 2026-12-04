# Projeto A3 FinTech Analytics — EQ05
# Semente: 4050369553 | CONFIG_BASE: 0x11 | CONFIG_COMPLIANCE: 0x01
# Execute após gerar os CSVs oficiais usando gerador_fintech.py.

import pandas as pd
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
from itertools import product

SEQ = 4050369553
CONFIG_BASE = 0x11
CONFIG_COMPLIANCE = 0x01
MASK_NIBBLE = 0x0F

# Ajuste o caminho, se os CSVs estiverem em outra pasta.
contas = pd.read_csv("contas_clientes.csv")
sessoes = pd.read_csv("sessoes_dispositivos.csv")
transacoes = pd.read_csv("transacoes_financeiras.csv")

# ---------------- ETAPA 1 — Auditoria de baixo nível e conjuntos ----------------
sessoes["flag_int"] = sessoes["flag_seguranca_hex"].map(
    lambda x: int(str(x), 16) if isinstance(x, str) else int(x)
)
sessoes["nibble"] = sessoes["flag_int"] & MASK_NIBBLE
ref_nibble = CONFIG_COMPLIANCE & MASK_NIBBLE
sessoes["divergencia"] = sessoes["nibble"] ^ ref_nibble
sessoes["status_auditoria"] = np.where(
    sessoes["divergencia"] == 0, "Íntegro (Conforme)", "Acesso Violado"
)
print("\\nETAPA 1.1 — Auditoria de sessões")
print(sessoes["status_auditoria"].value_counts())
print("Total íntegros:", (sessoes["divergencia"] == 0).sum())
print("Total violados:", (sessoes["divergencia"] > 0).sum())

dispositivos_suspeitos = (
    sessoes.groupby("id_dispositivo")["id_conta"]
    .nunique().loc[lambda x: x > 1]
)
print("\\nETAPA 1.2 — Dispositivos compartilhados")
for dispositivo in dispositivos_suspeitos.index:
    conjunto_contas = set(sessoes.loc[
        sessoes["id_dispositivo"] == dispositivo, "id_conta"
    ])
    print(dispositivo, conjunto_contas)

# ---------------- ETAPA 2 — Integridade cadastral e conjuntos ----------------
tx_cadastro_remetente = transacoes.merge(
    contas, left_on="conta_origem", right_on="id_conta",
    how="inner", suffixes=("", "_cad")
)
tx_preservadas = transacoes.merge(
    contas, left_on="conta_origem", right_on="id_conta",
    how="left", suffixes=("", "_cad"), indicator=True
)
print("\\nETAPA 2.1 — Comparação relacional")
print("Validação estrita (inner join):", len(tx_cadastro_remetente))
print("Preservação integral (left join):", len(tx_preservadas))

ids_cadastradas = set(contas["id_conta"])
origem_fantasma = ~transacoes["conta_origem"].isin(ids_cadastradas)
destino_fantasma = ~transacoes["conta_destino"].isin(ids_cadastradas)
tx_irregulares = transacoes.loc[origem_fantasma | destino_fantasma].copy()
contas_fantasma = (
    set(tx_irregulares["conta_origem"]) | set(tx_irregulares["conta_destino"])
) - ids_cadastradas
print("\\nETAPA 2.2 — Operações órfãs")
print("Contas fantasma:", contas_fantasma)
print("Transferências irregulares:", len(tx_irregulares))
print("Montante total (R$):", tx_irregulares["valor"].sum())

KA = set(contas["id_conta"].unique())
KB = set(transacoes["conta_origem"].unique())
KA_menos_KB = KA - KB
KB_menos_KA = KB - KA
symmetric_diff = KA ^ KB
union_ab = KA | KB
intersection_ab = KA & KB
print("\\nETAPA 2.3 — Balanço de conjuntos")
print("KA (cadastradas):", len(KA))
print("KB (remetentes):", len(KB))
print("KA - KB (ociosas):", KA_menos_KB, "| cardinalidade:", len(KA_menos_KB))
print("KB - KA (remetentes sem cadastro):", KB_menos_KA, "| cardinalidade:", len(KB_menos_KA))
print("KA △ KB:", symmetric_diff, "| cardinalidade:", len(symmetric_diff))
print("|KA ∪ KB|:", len(union_ab), "| |KA ∩ KB|:", len(intersection_ab))
print("Verificação |KA △ KB| = |KA ∪ KB| - |KA ∩ KB|:",
      len(symmetric_diff) == len(union_ab) - len(intersection_ab))

# ---------------- ETAPA 3 — Probabilidade e estatística ----------------
# Base de transações válidas: remetentes com cadastro localizado.
validas = tx_cadastro_remetente.copy()
validas["Acima_Limite"] = validas["valor"] > validas["limite_diario"]

dimensoes = ["tipo_conta", "regiao", "faixa_horaria", "Acima_Limite"]
valores_dim = [validas[col].dropna().unique().tolist() for col in dimensoes]
perfis_teoricos = pd.MultiIndex.from_product(valores_dim, names=dimensoes)
observados = validas.groupby(dimensoes, observed=True).size()
lacunas = perfis_teoricos.difference(observados.index)
total_teorico = int(np.prod([len(v) for v in valores_dim]))
print("\\nETAPA 3.1 — Espaço combinatório")
print("Total de perfis teóricos (produto das cardinalidades):", total_teorico)
print("Perfis observados:", len(observados))
print("Lacunas amostrais:", len(lacunas))
print("Combinações ausentes:", list(lacunas))

# Probabilidade condicional do alerta por faixa_horaria e tipo_conta
matriz_alertas = pd.crosstab(
    [validas["faixa_horaria"], validas["tipo_conta"]],
    validas["alerta_sistema"], normalize="index"
)
print("\\nETAPA 3.2 — Matriz condicional (linhas normalizadas)")
print(matriz_alertas)
if 1 in matriz_alertas.columns:
    perfil_max_alerta = matriz_alertas[1].idxmax()
    prob_max_alerta = matriz_alertas[1].max()
    print("Perfil com maior probabilidade de alerta:", perfil_max_alerta)
    print("Probabilidade máxima:", prob_max_alerta)
else:
    print("Não há coluna de alertas iguais a 1 nesta base.")

estat_regional = validas.groupby("regiao")["valor"].agg(
    contagem="count", media="mean", mediana="median",
    desvio_padrao="std", maximo="max"
)
estat_regional["distorcao_abs_media_mediana"] = (
    estat_regional["media"] - estat_regional["mediana"]
).abs()
# Índice de distorção operacional adotado neste script:
# diferença absoluta entre média e mediana; o guia não fornece fórmula
# explícita para o Índice de Dispersão Retroativa de Codd.
estat_regional["codd_retro_idx"] = estat_regional["distorcao_abs_media_mediana"]
print("\\nETAPA 3.3 — Estatística regional")
print(estat_regional)
print("Região com maior distorção (|média-mediana|):",
      estat_regional["distorcao_abs_media_mediana"].idxmax())

# ---------------- ETAPA 4 — Grafo direcionado ----------------
# O guia menciona um subconjunto de 10 a 12 vértices demarcados pelo gerador,
# mas não detalha no PDF como identificá-los nos CSVs.
# Preencha a lista abaixo com os IDs de contas desse subconjunto, conforme o gerador.
CONTAS_INVESTIGADAS = []  # ex.: [id1, id2, ...] — substituir pelos IDs oficiais

if len(CONTAS_INVESTIGADAS) < 1:
    print("\\nETAPA 4: Preencha CONTAS_INVESTIGADAS com os vértices definidos pelo gerador.")
else:
    sub = transacoes[
        transacoes["conta_origem"].isin(CONTAS_INVESTIGADAS)
        & transacoes["conta_destino"].isin(CONTAS_INVESTIGADAS)
    ].copy()
    vertices = list(CONTAS_INVESTIGADAS)
    M_df = pd.DataFrame(0, index=vertices, columns=vertices, dtype=int)
    for origem, destino in sub[["conta_origem", "conta_destino"]].drop_duplicates().itertuples(index=False):
        M_df.loc[origem, destino] = 1
    M = M_df.to_numpy(dtype=bool)
    print("\\nETAPA 4.1 — Matriz de adjacência booleana")
    print(M_df)

    # 4.2(a) Auto-transferências
    auto = [v for v in vertices if M_df.loc[v, v] == 1]
    print("Auto-transferências:", auto)

    # 4.2(b) Relações recíprocas; cada par é listado uma única vez.
    reciprocos = [(u, v) for i, u in enumerate(vertices) for v in vertices[i+1:]
                  if M_df.loc[u, v] == 1 and M_df.loc[v, u] == 1]
    print("Pares recíprocos:", reciprocos)

    # 4.2(c) Ciclos dirigidos simples de comprimento 3.
    G = nx.DiGraph()
    G.add_nodes_from(vertices)
    G.add_edges_from(sub[["conta_origem", "conta_destino"]].itertuples(index=False, name=None))
    ciclos3 = []
    for ciclo in nx.simple_cycles(G):
        if len(ciclo) == 3:
            ciclos3.append(ciclo)
    print("Ciclos direcionados de tamanho 3:", ciclos3)
    fechamento_tc = bool(ciclos3)
    print("fechamento_tc:", fechamento_tc)

    # 4.3 — Visualização. Vértices destacados: envolvidos em ciclos ou pares recíprocos.
    envolvidos_ciclos = set(v for c in ciclos3 for v in c)
    envolvidos_reciprocos = set(v for par in reciprocos for v in par)
    destacados = envolvidos_ciclos | envolvidos_reciprocos
    pos = nx.spring_layout(G, seed=SEQ)
    cores = ["tomato" if v in envolvidos_ciclos else
             "orange" if v in envolvidos_reciprocos else "skyblue"
             for v in G.nodes()]
    nx.draw(G, pos, with_labels=True, node_color=cores, node_size=900,
            arrows=True, font_size=8)
    plt.title("Grafo direcionado — EQ05")
    plt.show()
