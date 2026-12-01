#!/bin/bash
# usage: run.sh TOOL VARIANT   -> runs in runs/TOOL/VARIANT with transcripts.fa copied from data/VARIANT.fa
S=$HOME/.cache/fht-survey; D=$S/data; R1=$D/reads/r1.fq; R2=$D/reads/r2.fq
tool=$1; var=$2
W=$S/runs/$tool/$var; rm -rf $W; mkdir -p $W; cd $W || exit 1
case $tool in trinity*) cp $D/trinity-$var.fa transcripts.fa;; *) cp $D/$var.fa transcripts.fa;; esac
step() { # step NAME cmd...
  local n=$1; shift
  ( "$@" ) > $n.out 2> $n.err; local rc=$?
  echo -e "$n\t$rc" >> rc.tsv
}
envp() { export PATH=$S/envs/$1/bin:$PATH; }
case $tool in
  seqkit) envp tx
    step stats seqkit stats -a -T transcripts.fa
    step fx2tab seqkit fx2tab -n -i -l -g transcripts.fa
    step seq_ids seqkit seq -n -i transcripts.fa ;;
  salmon) envp tx
    step index salmon index -t transcripts.fa -i idx -p 4 -k 31
    step quant salmon quant -i idx -l A -1 $R1 -2 $R2 -p 1 -o quant --dumpEq
    envp tx; step corset corset -i salmon_eq_classes quant/aux_info/eq_classes.txt.gz ;;
  kallisto) envp kallisto
    step index kallisto index -i k.idx transcripts.fa
    step quant kallisto quant -i k.idx -o kq --seed 1 -t 1 $R1 $R2 ;;
  salmon110) envp salmon110
    step index salmon index -t transcripts.fa -i idx -p 4 -k 31
    step quant salmon quant -i idx -l A -1 $R1 -2 $R2 -p 1 -o quant --dumpEq
    envp tx; step corset corset -i salmon_eq_classes quant/aux_info/eq_classes.txt.gz ;;
  trinity) envp rsem; envp trinity; export PERL5LIB=$S/envs/rsem/lib/perl5/site_perl; U=$(dirname $(readlink -f $S/envs/trinity/bin/Trinity))
    step trinitystats perl $U/util/TrinityStats.pl transcripts.fa
    step g2t perl $U/util/support_scripts/get_Trinity_gene_to_trans_map.pl transcripts.fa
    step aea_rsem_prep perl $U/util/align_and_estimate_abundance.pl --transcripts transcripts.fa --seqType fq --est_method RSEM --aln_method bowtie2 --prep_reference --trinity_mode
    step aea_salmon_prep perl $U/util/align_and_estimate_abundance.pl --transcripts transcripts.fa --seqType fq --est_method salmon --prep_reference --trinity_mode
    step aea_rsem_run perl $U/util/align_and_estimate_abundance.pl --transcripts transcripts.fa --seqType fq --left $R1 --right $R2 --est_method RSEM --aln_method bowtie2 --trinity_mode --output_dir aea_rsem --thread_count 4 ;;
  trinitys110) envp trinity; envp salmon110; U=$(dirname $(readlink -f $S/envs/trinity/bin/Trinity))
    step aea_salmon_prep perl $U/util/align_and_estimate_abundance.pl --transcripts transcripts.fa --seqType fq --est_method salmon --prep_reference --trinity_mode
    step aea_salmon_run perl $U/util/align_and_estimate_abundance.pl --transcripts transcripts.fa --seqType fq --left $R1 --right $R2 --est_method salmon --trinity_mode --output_dir aea_salmon --thread_count 1 ;;
  trinitymaster) envp rsem; envp trinity; export PERL5LIB=$S/envs/rsem/lib/perl5/site_perl; U=$S/src/trinity-master
    step trinitystats perl $U/util/TrinityStats.pl transcripts.fa
    step g2t perl $U/util/support_scripts/get_Trinity_gene_to_trans_map.pl transcripts.fa ;;
  rsem) envp rsem; export PATH=$PATH:$S/envs/trinity/bin   # bowtie2 from trinity env
    step prep rsem-prepare-reference transcripts.fa ref
    step prep_bt2 rsem-prepare-reference --bowtie2 transcripts.fa refbt
    step calc rsem-calculate-expression --paired-end --bowtie2 -p 4 --seed 1 $R1 $R2 refbt out ;;
  cdhit) envp tx
    step cdhit cd-hit-est -i transcripts.fa -o cdhit.fa -c 0.95 -n 10 -T 4 -M 2000 -d 0 ;;
  td700) envp td
    step transdecoder TransDecoder -t transcripts.fa ;;
  td571) envp td571
    step longorfs TransDecoder.LongOrfs -t transcripts.fa
    step predict TransDecoder.Predict -t transcripts.fa --no_refine_starts ;;
  pytd) export PATH=$S/pytd/bin:$PATH
    step longorfs pytransdecoder longorfs -t transcripts.fa
    step predict pytransdecoder predict -t transcripts.fa ;;
  buscoP) envp busco; export PYTHONPATH=$S/patched
    step busco busco -i transcripts.fa -m transcriptome -l eukaryota_odb12 --offline --download_path $S/busco_downloads -c 4 -o b --out_path . ;;
  busco|buscoT) envp busco
    step busco busco -i transcripts.fa -m transcriptome -l eukaryota_odb12 --offline --download_path $S/busco_downloads -c 4 -o b --out_path . ;;
  rnaquast) envp rnaquast
    step rnaquast python $S/envs/rnaquast/bin/rnaQUAST.py -c transcripts.fa -r $D/genome.fa --gtf $D/genes.gtf -o rq -t 4 --no_plots ;;
  evigene) envp evg
    step tr2aacds env PATH=$PATH perl $S/src/evigene/scripts/prot/tr2aacds4.pl -log -cdna transcripts.fa -NCPU 4 -MAXMEM 3000 ;;
  *) echo unknown tool; exit 2;;
esac
cat rc.tsv | sed "s/^/$tool $var /"
