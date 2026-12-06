E=/home/user/analise-conteudos/scripts/edicao; M=/tmp/claude-0/-home-user/08ff2e97-1c00-521c-b15a-0d74ee7add1d/scratchpad/meus; O=$M/../entregas
set -a; source $E/padrao.env; set +a; export FONTDIR=$E/fontes
r(){ n=$1; shift; fim=$1; shift; out=$1; shift; cd $M/v_$n && env "$@" python3 $E/renderizar_reel.py cut.mov cut_words.json ../../calca/yunet.onnx master.mp4 2>&1 | grep frames && python3 $E/emendar_trechos.py master.mp4 $O/$out '[[0,'$fim',0]]' celular | tail -1; }
( r IMG_2731 32.26 meus_2731_blusa_paete_wide_tiktok_MAXIMA.mp4 CAP_FROM=2.7 CAP_Y2=960 'CAP_RANGES=[[25.98,29.01],[29.11,99]]'
  r IMG_8461 20.56 meus_8461_vestido_curto_paete_tiktok_MAXIMA.mp4 CAP_FROM=2.9 SOMBRA=1.6 CAP_Y2=960 'CAP_RANGES=[[11.24,15.26],[19.23,99]]'
  r IMG_9245 15.48 meus_9245_pantalona_tiktok_MAXIMA.mp4 CAP_FROM=2.7 CAP_Y=1080 'SEM_ZOOM=[[0,99]]' ) &
( r IMG_5390 27.92 meus_5390_macacao_tiktok_MAXIMA.mp4 CAP_FROM=2.7 CAP_Y2=960 'CAP_RANGES=[[19.27,22.54],[24.74,99]]'
  r IMG_8516 27.67 meus_8516_vestido_longo_paete_tiktok_MAXIMA.mp4 CAP_FROM=2.7 SOMBRA=1.6 CAP_Y2=960 'CAP_RANGES=[[18.12,22.93],[25.01,99]]' ) &
wait; echo ALLDONE2
