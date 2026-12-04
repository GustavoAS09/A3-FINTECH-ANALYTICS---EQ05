import pandas as pd, numpy as np, networkx as nx, matplotlib.pyplot as plt
contas=pd.read_csv('contas_clientes.csv'); sessoes=pd.read_csv('dispositivos_autenticados.csv'); trans=pd.read_csv('transacoes_financeiras.csv')
# Etapa 1
sessoes['flag_int']=sessoes.flag_seguranca_hex.map(lambda x:int(str(x),16))
sessoes['nibble']=sessoes.flag_int & 0x0F
sessoes['divergencia']=sessoes.nibble ^ 0x01
sessoes['status']=np.where(sessoes.divergencia==0,'Conforme','Violado')
print('\nE1.1',sessoes.status.value_counts().to_dict())
devs=sessoes.groupby('id_device').id_conta.nunique(); suspeitos=devs[devs>1].index
print('E1.2 dispositivos suspeitos:',[(d,sorted(set(sessoes.loc[sessoes.id_device==d,'id_conta']))) for d in suspeitos])
# etapa2 merges
cad=trans.merge(contas,left_on='id_conta_origem',right_on='id_conta',how='inner')
pres=trans.merge(contas,left_on='id_conta_origem',right_on='id_conta',how='left',indicator=True)
print('\nE2.1 strict/preserve:',len(cad),len(pres))
ids=set(contas.id_conta); orphan=~trans.id_conta_origem.isin(ids) | ~trans.id_conta_destino.isin(ids)
irreg=trans.loc[orphan]; fantasmas=(set(irreg.id_conta_origem)|set(irreg.id_conta_destino))-ids
print('E2.2 contas fantasmas',sorted(fantasmas),'tx',len(irreg),'montante',irreg.valor.sum())
KA=set(contas.id_conta); KB=set(trans.id_conta_origem); print('E2.3 KA-KB',sorted(KA-KB),len(KA-KB),'KB-KA',sorted(KB-KA),len(KB-KA),'symdiff',len(KA^KB),'union',len(KA|KB),'intersection',len(KA&KB),'identity',len(KA^KB)==len(KA|KB)-len(KA&KB))
# E3
valid=cad.copy(); valid['Acima_Limite']=valid.valor>valid.limite_operacional
# categories of actual unique values per dims
cols=['tipo_conta','regiao','faixa_horaria','Acima_Limite']; dims=[valid[c].dropna().unique() for c in cols]
full=pd.MultiIndex.from_product(dims,names=cols); counts=valid.groupby(cols,observed=True).size(); gaps=full.difference(counts.index)
print('\nE3.1 cardinalities',[len(x) for x in dims], 'theoretical',np.prod([len(x) for x in dims]),'observed',len(counts),'gaps',len(gaps),list(gaps))
# conditional cross tab
ct=pd.crosstab([valid.faixa_horaria,valid.tipo_conta],valid.alerta_fraude,normalize='index')
print('\nE3.2 crosstab\n',ct); maxprof=ct[1].idxmax(); print('max profile',maxprof,'prob',ct[1].max())
# stats
stats=valid.groupby('regiao').valor.agg(contagem='count',media='mean',mediana='median',desvio_padrao='std',maximo='max');stats['distorcao']=abs(stats.media-stats.mediana);stats['codd_retro_idx']=stats.distorcao
print('\nE3.3\n',stats);print('max distortion',stats.distorcao.idxmax())
# E4
vertices=[f'CTA_{1000+i}' for i in range(10)]
sub=trans[trans.id_conta_origem.isin(vertices)&trans.id_conta_destino.isin(vertices)]
Mdf=pd.DataFrame(0,index=vertices,columns=vertices,dtype=int)
for u,v in sub[['id_conta_origem','id_conta_destino']].drop_duplicates().itertuples(index=False): Mdf.loc[u,v]=1
print('\nE4.1 matrix\n',Mdf)
selfloops=[v for v in vertices if Mdf.loc[v,v]]
rec=[(u,v) for i,u in enumerate(vertices) for v in vertices[i+1:] if Mdf.loc[u,v] and Mdf.loc[v,u]]
G=nx.DiGraph();G.add_nodes_from(vertices);G.add_edges_from(sub[['id_conta_origem','id_conta_destino']].itertuples(index=False,name=None))
cycles=[c for c in nx.simple_cycles(G) if len(c)==3]
print('E4.2 self loops',selfloops,'reciprocal pairs',rec,'3cycles',cycles,'closure',bool(cycles))
# graph plot save
involved_cycles=set(x for cyc in cycles for x in cyc); involved_rec=set(x for pair in rec for x in pair)
pos=nx.spring_layout(G,seed=4050369553); node_colors=['red' if v in involved_cycles else 'orange' if v in involved_rec else 'skyblue' for v in G.nodes()]
nx.draw(G,pos,with_labels=True,node_color=node_colors,node_size=850,arrows=True,font_size=8);plt.title('EQ05 — Grafo direcionado');plt.tight_layout();plt.savefig('grafo_eq05.png',dpi=180);plt.close()
