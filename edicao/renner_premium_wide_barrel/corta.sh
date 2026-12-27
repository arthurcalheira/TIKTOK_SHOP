# uso: bash corta.sh DIR "vocabulário"
cd /tmp/claude-0/s/099323467776/scratchpad/premium/$1; export HF_HOME=/tmp/claude-0/s/099323467776/scratchpad/hf HF_HUB_OFFLINE=1 SP=1.25
python3 /tmp/claude-0/s/099323467776/scratchpad/pipe/scripts/edicao/cortar_por_fala.py $PWD $PWD/blocos.json "$2" 2>&1 | tail -1; cp cut_words.json cut_words_orig.json; python3 ../pos.py 2>/dev/null; ffmpeg -v error -y -i cut.mov -vf "fps=1,scale=-2:330,tile=13x4" -frames:v 1 s_cut.jpg; echo PRONTO
