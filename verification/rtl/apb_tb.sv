`timescale 1ns/1ps
module apb_tb;
 logic clk=0,reset_n=0,psel=0,penable=0,pwrite=0,cmp_async=0;
 logic [7:0] paddr;logic [31:0] pwdata,prdata;logic pready,pslverr,irq,discharge,sleep; logic [2:0] en_n;
 touch_apb dut(.*);
 always #10 clk=~clk;
 integer cnt[0:7],f,j,total=0,mode,warm,expected,age;
 integer first_score,second_score,pair_count=0;time ts;
 task bus(input bit wr,input integer addr,input integer word,input bit bad);
 begin
    @(negedge clk);psel=1;pwrite=wr;paddr=addr;pwdata=word;
    @(negedge clk);penable=1;#1;
    if(pready!==1 || pslverr!==bad || (!wr && !bad && prdata!==word))$fatal(1,"APB addr %d got %d wanted %d",addr,prdata,word);
    @(negedge clk);psel=0;penable=0;
 end endtask
 always @(negedge clk) if(reset_n)begin
    if(sleep && (!discharge || en_n!=7))$fatal(1,"sleep safety");
    if(en_n!=7 && discharge)$fatal(1,"overlap");
 end
 bit ext=0;
 task replay(input integer slow,input integer w,input integer check_wake);
 integer i,first,duration,t;
 begin
   if(check_wake)begin wait(!sleep);@(negedge clk);end
   else begin wait(en_n==6);@(negedge clk);end
   t=check_wake?0:100;
   for(i=0;i<8;i=i+1) begin
      first=w+100+(i/2)*1125+(i>=4?12:0)+(i%2)*730+slow*500*i+ext*((i/2)*2500+(i%2)*2000);
      duration=(i%2?240:650)+slow*500+ext*(i%2?500:2000);
      while(t<first)begin
          if(en_n!==7||discharge!==(t<first-10)||sleep)$fatal(1,"settle t=%d en=%b sleep=%b dis=%b slow=%b",t,en_n,sleep,discharge,slow);
          @(negedge clk);t=t+1;
      end
      repeat(duration)begin
          if(en_n!==(i%2?3:6)||discharge||sleep)$fatal(1,"enable at %d",t);
          if(t-first==6)cmp_async=1; // one-clock glitch, must be ignored
        if(t-first==7)cmp_async=0;
        if((t-first)==cnt[i]-1)cmp_async=1;
          @(negedge clk);t=t+1;
      end
      if(en_n!==7||discharge)$fatal(1,"deadtime");
      @(negedge clk);t=t+1;cmp_async=0;
   end
   repeat(2) @(negedge clk);if(!sleep)$fatal(1,"late powerdown");
 end endtask
 task readback;
 begin
    wait(irq);bus(0,12,expected,0);
    for(j=0;j<4;j=j+1)bus(0,16+4*j,(cnt[2*j+1]<<16)|cnt[2*j],0);
    bus(1,0,5,1);bus(1,4,1,0);if(irq)$fatal(1,"irq clear");
 end endtask
 initial begin
   #55;reset_n=1;bus(0,8,100,0);bus(1,12,0,1);bus(0,5,0,1);
   f=$fopen("vectors.txt","r");
   while($fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d\n",mode,warm,expected,cnt[0],cnt[1],cnt[2],cnt[3],cnt[4],cnt[5],cnt[6],cnt[7])==11)begin
      bus(1,8,warm,0);
      fork
        begin bus(1,0,5+mode*8,0);bus(1,0,5,1);bus(1,8,1,1);end
        replay(mode,warm,1);
      join
      readback();total=total+1;
   end
   if(total!=156)$fatal(1,"missing vectors");
   bus(1,8,1001,1);bus(1,8,100,0);
   f=$fopen("pair_vectors.txt","r");
   while($fscanf(f,"%d %d %d %d %d %d %d %d %d\n",first_score,cnt[0],cnt[1],cnt[2],cnt[3],cnt[4],cnt[5],cnt[6],cnt[7])==9)begin
      fork bus(1,0,37,0);begin wait(!sleep);ts=$time;replay(0,100,1);end join
      if(irq)$fatal(1,"early IRQ");
      if($fscanf(f,"%d %d %d %d %d %d %d %d %d\n",second_score,cnt[0],cnt[1],cnt[2],cnt[3],cnt[4],cnt[5],cnt[6],cnt[7])!=9)$fatal(1,"short pair");
      wait(!sleep);if($time-ts!=200120)$fatal(1,"gap %t",$time-ts);replay(0,100,1);
      wait(irq);bus(0,32,first_score,0);expected=(first_score+second_score)/2;readback();pair_count=pair_count+1;
   end
   if(pair_count!=64)$fatal(1,"missing pairs");
   for(j=0;j<8;j=j+1)cnt[j]=j%2?270:900;expected=98742;
   bus(1,8,0,0);fork bus(1,0,45,0);begin wait(!sleep);ts=$time;replay(1,0,1);end join
   wait(!sleep);if($time-ts!=200120)$fatal(1,"long gap");replay(1,0,1);wait(irq);expected=(900*270*256)/630;readback();
   // Optional fixed vector for automatic mode transition, stalled short shot and retry.
   for(j=0;j<8;j=j+1)cnt[j]=j%2?120:480; expected=40960;
   bus(1,8,1,0);
   fork bus(1,0,29,0);replay(1,1,1);join
   wait(irq);bus(0,4,41,0);readback();
   bus(1,0,21,0);wait(en_n==6);wait(en_n==7);replay(1,0,0);wait(irq);bus(0,4,25,0);readback();
   // A failed second short measurement must discard the first score and restart both long.
   fork bus(1,0,29,0);replay(1,1,1);join
   readback();
   fork bus(1,0,53,0);replay(0,1,1);join
   wait(sleep);wait(!sleep);wait(en_n==6);wait(sleep);wait(!sleep);ts=$time;
   for(j=0;j<8;j=j+1)cnt[j]=j%2?200:800;expected=68266;
   replay(1,1,1);wait(!sleep);if($time-ts!=200120)$fatal(1,"retry gap");replay(1,1,1);
   wait(irq);bus(0,4,25,0);bus(0,32,expected,0);readback();
   bus(1,0,7,0);wait(irq);bus(0,4,5,0);bus(0,12,0,0);bus(1,4,1,0);
   cmp_async=1;bus(1,0,5,0);wait(irq);bus(0,4,5,0);bus(1,4,1,0);cmp_async=0;
   for(j=0;j<8;j=j+1)cnt[j]=j%2?120:480;
   fork bus(1,0,7,0);replay(0,1,1);join
   wait(irq);repeat(8)@(negedge clk);if(!sleep)$fatal(1,"overrun");
   bus(1,4,1,0);wait(!sleep);@(negedge clk);reset_n=0;#5;if(!sleep||!discharge||en_n!==7||irq)$fatal(1,"reset");
   reset_n=1;ext=1;bus(1,8,1000,0);
   for(j=0;j<8;j=j+1)cnt[j]=j%2?720:2450;
   fork bus(1,0,109,0);begin wait(!sleep);ts=$time;replay(1,1000,1);end join
   wait(!sleep);if($time-ts!=400120)$fatal(1,"extended gap");replay(1,1000,1);
   wait(irq);expected=(2450*720*256)/1730;bus(0,0,108,0);readback();
   $display("PASS extended mode, 400.12 us spacing, slow/fast slots and Q8 readback");
   $display("PASS %d analog vectors, 64 paired scores, sample order, Q8 score, wake, IRQ, retry, fault, continuous and reset",total);$finish;
 end
 initial #50000000 $fatal(1,"watchdog");
endmodule
