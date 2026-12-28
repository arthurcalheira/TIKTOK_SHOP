# 27/12: pasta "Cea comprinhas": introdução com a sacola (IMG_5319) + SÓ a calça barrel (IMG_5342, 19,80–31,26 e 32,68–36,32). C&A.
# O Whisper copiou o vocabulário no trecho do meio: as palavras certas vêm da transcrição do bruto (tempos convertidos para o corte, 1,25x).
import json,os
exec(open(os.path.join(os.environ["EDICAO"],'config_base.py')).read())
B0=(8.79-4.85)/1.25; B1=B0+(31.26-19.80)/1.25
c=lambda x: round(B0+(x-19.80)/1.25,3)
f=lambda x: round(B1+(x-32.68)/1.25,3)
bruto=[(19.80,"Essa"),(19.90,"calça"),(20.32,"barrel,"),(20.74,"que"),(20.84,"é"),(20.92,"a"),(20.96,"minha"),(21.02,"nova"),(21.36,"calça"),(21.82,"barrel"),(22.20,"da"),(22.82,"C&A."),(23.34,"Ela"),(23.80,"tem"),(23.98,"modelagem"),(24.38,"ampla,"),(25.06,"uso"),(25.26,"o"),(25.38,"tamanho"),(25.54,"34"),(25.96,"dela,"),(26.40,"gente."),(26.74,"Olha"),(27.24,"como"),(27.58,"ela"),(27.76,"veste"),(28.22,"bem,"),(28.98,"super"),(30.16,"estilosa!"),(31.20,"")]
final=[(32.70,"Pra"),(32.76,"ficar"),(33.00,"com"),(33.50,"o"),(33.56,"look"),(33.78,"mais"),(34.02,"despojado,"),(34.76,"colocar"),(34.98,"com"),(35.30,"tênis"),(35.78,"também."),(36.30,"")]
meio=[[c(a),c(b),w] for (a,w),(b,_) in zip(bruto,bruto[1:])]
fim=[[f(a),f(b),w] for (a,w),(b,_) in zip(final,final[1:])]
W=[[0.2,0.70,"Comprona"],[0.70,0.82,"de"],[0.82,1.33,"verão"],[1.33,1.44,"na"],[1.44,1.92,"C&A."],[1.94,2.13,"Gente,"],[2.13,2.3,"será"],[2.3,2.37,"que"],[2.37,2.45,"a"],[2.45,2.69,"C&A"],[2.69,3.10,"acertou?"]]+meio+fim
d["words"]=W; Y=200
d["dest"]=[["COMPRONA DE VERÃO NA C&A\nserá que a C&A acertou?",0,B0-0.07,Y,62],["Calça barrel da C&A",c(19.8),c(23.2),Y,68],["Modelagem ampla",c(23.4),c(25.0),Y,70],["Uso o tamanho 34",c(25.06),c(26.6),Y,70],
 ["Olha como veste bem",c(26.74),c(28.9),Y,66],["Super estilosa",c(28.98),B1-0.1,Y,70],["Look mais despojado",f(32.72),f(34.65),Y,66],["Com tênis também",f(34.76),"END",Y,70],
 ["SETAD|confere seu tamanho aqui",c(25.06),c(28.8)],["SETAD|a calça tá aqui no carrinho",c(28.98),"END"]]
d["labels"]=[]; d["rep"]=[]; d["repall"]={}; d["frases"]=[]
json.dump(d,open(p,"w"),ensure_ascii=False)
for x in d["dest"]: print(x)
print(" ".join(f"{w[2]}@{w[0]}" for w in d["words"]))
