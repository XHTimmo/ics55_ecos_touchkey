.subckt touchcore sense vdd vss rst en1 en2 en4 out sleep
XMunit4z0 n4 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit2z1 n2 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunitbiasz2 bn bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit1z3 n1 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit4z4 n4 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunitrefz5 bp bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit4z6 n4 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunitbiasz7 bn bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit2z8 n2 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit4z9 n4 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit4z10 n4 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit2z11 n2 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunitbiasz12 bn bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit4z13 n4 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunitrefz14 bp bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit4z15 n4 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit1z16 n1 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunitbiasz17 bn bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit2z18 n2 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunit4z19 n4 bp vdd vdd pm1p2_svt_lp w=1u l=1u nf=1 mr=1
XMunitplusz0 left sense tail vss nm1p2_svt_lp w=2.5u l=0.36u nf=1 mr=1
XMunitminusz1 right ref tail vss nm1p2_svt_lp w=2.5u l=0.36u nf=1 mr=1
XMunitminusz2 right ref tail vss nm1p2_svt_lp w=2.5u l=0.36u nf=1 mr=1
XMunitplusz3 left sense tail vss nm1p2_svt_lp w=2.5u l=0.36u nf=1 mr=1
XMunitlz0 left left vdd vdd pm1p2_svt_lp w=1u l=0.5u nf=1 mr=1
XMunitrz1 right left vdd vdd pm1p2_svt_lp w=1u l=0.5u nf=1 mr=1
XMunitrz2 right left vdd vdd pm1p2_svt_lp w=1u l=0.5u nf=1 mr=1
XMunitlz3 left left vdd vdd pm1p2_svt_lp w=1u l=0.5u nf=1 mr=1
XMdis sense rst vss vss nm1p2_svt_lp w=4u l=0.12u nf=1 mr=1
XMs1 sense en1 n1 vdd pm1p2_svt_lp w=1u l=0.12u nf=1 mr=1
XMs2 sense en2 n2 vdd pm1p2_svt_lp w=2u l=0.12u nf=1 mr=1
XMs4 sense en4 n4 vdd pm1p2_svt_lp w=4u l=0.12u nf=1 mr=1
XMdiode bn bn vss vss nm1p2_svt_lp w=2u l=0.5u nf=1 mr=1
XMtail tail bn vss vss nm1p2_svt_lp w=4u l=0.5u nf=1 mr=1
XMpa bar right vdd vdd pm1p2_svt_lp w=.6u l=.12u nf=1 mr=1
XMna bar right vss vss nm1p2_svt_lp w=.3u l=.12u nf=1 mr=1
XMpb out bar vdd vdd pm1p2_svt_lp w=.6u l=.12u nf=1 mr=1
XMnb out bar vss vss nm1p2_svt_lp w=.3u l=.12u nf=1 mr=1
XMclear right rst vss vss nm1p2_svt_lp w=.5u l=.18u nf=1 mr=1
XMip wake sleep vdd vdd pm1p2_svt_lp w=1u l=.18u nf=1 mr=1
XMin wake sleep vss vss nm1p2_svt_lp w=.5u l=.18u nf=1 mr=1
XMgate vb wake vss vss nm1p2_svt_lp w=2u l=.36u nf=1 mr=1
XMoff bp wake vdd vdd pm1p2_svt_lp w=.6u l=.5u nf=1 mr=1
XMstop bn sleep vss vss nm1p2_svt_lp w=.5u l=.5u nf=1 mr=1
XMdiv vt sleep vdd vdd pm1p2_svt_lp w=3u l=.36u nf=1 mr=1
XMfb left out tail vss nm1p2_svt_lp w=.14u l=4u nf=1 mr=1
XRbias0 bp bias1 re_hrpo_2t w=2u l=64u mr=1
XRbias1 bias1 bias2 re_hrpo_2t w=2u l=64u mr=1
XRbias2 bias2 bias3 re_hrpo_2t w=2u l=64u mr=1
XRbias3 bias3 bias4 re_hrpo_2t w=2u l=64u mr=1
XRbias4 bias4 bias5 re_hrpo_2t w=2u l=64u mr=1
XRbias5 bias5 bias6 re_hrpo_2t w=2u l=64u mr=1
XRbias6 bias6 bias7 re_hrpo_2t w=2u l=64u mr=1
XRbias7 bias7 bias8 re_hrpo_2t w=2u l=64u mr=1
XRbias8 bias8 bias9 re_hrpo_2t w=2u l=64u mr=1
XRbias9 bias9 bias10 re_hrpo_2t w=2u l=64u mr=1
XRbias10 bias10 bias11 re_hrpo_2t w=2u l=64u mr=1
XRbias11 bias11 bias12 re_hrpo_2t w=2u l=64u mr=1
XRbias12 bias12 bias13 re_hrpo_2t w=2u l=64u mr=1
XRbias13 bias13 bias14 re_hrpo_2t w=2u l=64u mr=1
XRbias14 bias14 bias15 re_hrpo_2t w=2u l=64u mr=1
XRbias15 bias15 bias16 re_hrpo_2t w=2u l=64u mr=1
XRbias16 bias16 bias17 re_hrpo_2t w=2u l=64u mr=1
XRbias17 bias17 bias18 re_hrpo_2t w=2u l=64u mr=1
XRbias18 bias18 bias19 re_hrpo_2t w=2u l=64u mr=1
XRbias19 bias19 bias20 re_hrpo_2t w=2u l=64u mr=1
XRbias20 bias20 bias21 re_hrpo_2t w=2u l=64u mr=1
XRbias21 bias21 vb re_hrpo_2t w=2u l=64u mr=1
XRupper0 vt upper1 re_hrpo_2t w=2u l=64u mr=1
XRupper1 upper1 upper2 re_hrpo_2t w=2u l=64u mr=1
XRupper2 upper2 upper3 re_hrpo_2t w=2u l=64u mr=1
XRupper3 upper3 upper4 re_hrpo_2t w=2u l=64u mr=1
XRupper4 upper4 upper5 re_hrpo_2t w=2u l=64u mr=1
XRupper5 upper5 upper6 re_hrpo_2t w=2u l=64u mr=1
XRupper6 upper6 upper7 re_hrpo_2t w=2u l=64u mr=1
XRupper7 upper7 upper8 re_hrpo_2t w=2u l=64u mr=1
XRupper8 upper8 upper9 re_hrpo_2t w=2u l=64u mr=1
XRupper9 upper9 upper10 re_hrpo_2t w=2u l=64u mr=1
XRupper10 upper10 upper11 re_hrpo_2t w=2u l=64u mr=1
XRupper11 upper11 upper12 re_hrpo_2t w=2u l=64u mr=1
XRupper12 upper12 upper13 re_hrpo_2t w=2u l=64u mr=1
XRupper13 upper13 ref re_hrpo_2t w=2u l=64u mr=1
XRlower0 ref lower1 re_hrpo_2t w=2u l=64u mr=1
XRlower1 lower1 lower2 re_hrpo_2t w=2u l=64u mr=1
XRlower2 lower2 lower3 re_hrpo_2t w=2u l=64u mr=1
XRlower3 lower3 lower4 re_hrpo_2t w=2u l=64u mr=1
XRlower4 lower4 lower5 re_hrpo_2t w=2u l=64u mr=1
XRlower5 lower5 lower6 re_hrpo_2t w=2u l=64u mr=1
XRlower6 lower6 lower7 re_hrpo_2t w=2u l=64u mr=1
XRlower7 lower7 lower8 re_hrpo_2t w=2u l=64u mr=1
XRlower8 lower8 lower9 re_hrpo_2t w=2u l=64u mr=1
XRlower9 lower9 lower10 re_hrpo_2t w=2u l=64u mr=1
XRlower10 lower10 lower11 re_hrpo_2t w=2u l=64u mr=1
XRlower11 lower11 lower12 re_hrpo_2t w=2u l=64u mr=1
XRlower12 lower12 lower13 re_hrpo_2t w=2u l=64u mr=1
XRlower13 lower13 vss re_hrpo_2t w=2u l=64u mr=1
.ends
