`timescale 1ns/1ps
module wave_tb;
 logic clk=0,reset_n=1,psel=0,penable=0,pwrite=0,cmp_async=0;
 logic [7:0] paddr;logic [31:0] pwdata,prdata;logic pready,pslverr,irq,discharge,sleep; logic [2:0] en_n;
 touch_apb dut(.*);
 always #10 clk=~clk;
 integer f,phase,score,n,word,i,ctrl,passed=0;
 real cap;
 initial begin
   #1;reset_n=0;#54;reset_n=1; f=$fopen("samples.txt","r");
   while($fscanf(f,"%d %f %d %d %d\n",phase,cap,score,n,ctrl)==5)begin
     @(negedge clk);psel=1;penable=0;pwrite=1;paddr=0;pwdata=ctrl;
     @(negedge clk);penable=1;
     for(i=0;i<n;i=i+1)begin
       if($fscanf(f,"%d\n",word)!=1)$fatal(1,"Bad sample");
       cmp_async=word[5];@(posedge clk);#3;
       if({sleep,discharge,en_n}!==word[4:0])$fatal(1,"Stimulus drift at cycle %d phase %d",i,phase);
       @(negedge clk);psel=0;penable=0;pwrite=0;
     end
     paddr=12;psel=1;@(negedge clk);penable=1;#2;
     if(irq!==1 || pslverr!==0 || prdata!==score)$fatal(1,"Wrong score %d expected %d",prdata,score);
     $display("phase=%d cap=%0.1f pF score_q8=%d",phase,cap,prdata);passed=passed+1;
     @(negedge clk);penable=0;pwrite=1;paddr=4;pwdata=1;
     @(negedge clk);penable=1;@(negedge clk);psel=0;penable=0;
   end
   if(passed!=18)$fatal(1,"missing traces");$display("PASS 18 B7 continuous waveform replays and APB scores");$finish;
 end
endmodule
