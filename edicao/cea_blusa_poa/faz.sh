# uso: faz.sh so_render|tudo NOME DIR LOG SAIDA
cd /tmp/claude-0/s/099323467776/scratchpad/poa2; export PECAS=/home/user/TIKTOK_SHOP/edicao/cea_blusa_poa; [ $1 = tudo ] && python3 /home/user/TIKTOK_SHOP/edicao/novos_loja_oficial/montar.py $2 $3 $4 > $3/m.log 2>&1
read A B C < $3/params.txt; bash render.sh $3 $5 $A $B 1480 $C > $3/r.log 2>&1
