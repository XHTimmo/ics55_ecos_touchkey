// Single channel B7. 32-bit APB, 50 MHz, full words only. All analog drives registered.
module touch_apb(
 input logic clk,reset_n,psel,penable,pwrite,cmp_async,
 input logic [7:0] paddr, input logic [31:0] pwdata,
 output logic [31:0] prdata,output logic pready,pslverr,irq,discharge,sleep,
 output logic [2:0] en_n);
 typedef enum logic [3:0] {IDLE,WARM,LAUNCH,SCAN,LOAD,DIVIDE,COMMIT,POWERDOWN,WAIT_PAIR,RESTART} state_t;
 state_t state;
 logic ie,auto_mode,force_long,stream,ready,fault,slow,learned_short,retried;
 logic paired,second,extended;
 logic [14:0] pair_age;
 wire [14:0] pair_limit=extended?15'd20005:15'd10005;
 logic [31:0] first_score,first_saved;

 logic [15:0] warm_setting,warm_left;
 logic [127:0] samples,buffered;
 logic [31:0] score;
 logic [1:0] pair_idx;
 logic [5:0] steps;
 logic [11:0] divisor;
 logic [12:0] rem;
 logic [31:0] quotient;
 logic [33:0] sum;
 wire [32:0] pair_sum={1'b0,first_score}+{1'b0,sum[33:2]};
 logic safe_short;
 wire busy=state!=IDLE;
 wire finished,failed,burst_busy;
 wire transfer=psel && penable;
 wire writable=paddr==0 || paddr==4 || paddr==8;
 wire valid=writable || paddr==12 || paddr==32 || (paddr>=16 && paddr<=28 && paddr[1:0]==0);
 wire bad_write=!writable || (busy && paddr!=4) || (paddr==0 && pwdata[0] && ready) || (paddr==8 && pwdata>1000);
 assign pready=1;
 assign pslverr=transfer && (!valid || (pwrite && bad_write));
 wire write=transfer && pwrite && !pslverr;
 wire ctrl=write && paddr==0;
 wire ack=write && paddr==4 && pwdata[0];
 wire begin_scan=ctrl ? pwdata[0] : (stream && !ready && !fault && !transfer);
 assign irq=ie && ready;
 wire requested_long=(ctrl?pwdata[3]:force_long) || ((ctrl?pwdata[4]:auto_mode)&& !learned_short);
 wire second_start=state==WAIT_PAIR && pair_age==pair_limit;
 wire direct_start=((state==IDLE && begin_scan) || second_start || state==RESTART) && warm_setting==0;
 wire launch_now=(state==LAUNCH) || direct_start;
 wire burst_long=(direct_start && state==IDLE)?requested_long:slow;
 wire burst_extended=(direct_start && ctrl)?pwdata[6]:extended;
 touch_burst seq(.extended(burst_extended),.clk(clk),.reset_n(reset_n),.start(launch_now),.long_mode(burst_long),.cmp_async(cmp_async),
    .en_n(en_n),.discharge(discharge),.busy(burst_busy),.done(finished),.fault(failed),.samples(samples));
 always_comb begin
   case(paddr)
    0: prdata={25'd0,extended,paired,auto_mode,force_long,ie,stream,1'b0};
    32: prdata=first_saved;
    4: prdata={26'd0,learned_short,retried,slow,fault,busy,ready};
    8: prdata={16'd0,warm_setting};
    12: prdata=score;
    16,20,24,28: prdata=buffered[32*paddr[3:2]+:32];
    default: prdata=0;
   endcase
 end
 wire [15:0] a=samples[32*pair_idx+:16];
 wire [15:0] b=samples[32*pair_idx+16+:16];
 wire [23:0] product_ab=a[11:0]*b[11:0];
 wire [12:0] trial={rem[11:0],quotient[31]};
 wire ge=trial>={1'b0,divisor};
 wire [31:0] next_q={quotient[30:0],ge};
 wire [33:0] next_sum=sum+next_q;
 // Captured samples are timing-corrected in touch_burst. Compute floor(256*a*b/(a-b))
 // serially, then average four Q8 results. No combinational divider.
 always_ff @(posedge clk or negedge reset_n) begin
  if(!reset_n) begin
   state<=IDLE;ie<=0;auto_mode<=1;force_long<=0;stream<=0;sleep<=1;
   paired<=0;second<=0;extended<=0;pair_age<=0;first_score<=0;first_saved<=0;
   ready<=0;fault<=0;slow<=1;learned_short<=0;retried<=0;warm_setting<=100;
   warm_left<=0;buffered<=0;score<=0;sum<=0;pair_idx<=0;steps<=0;
   rem<=0;divisor<=0;quotient<=0;safe_short<=0;
  end else begin
   if(busy && paired && !second && pair_age<pair_limit)pair_age<=pair_age+1;
   if(ctrl)begin extended<=pwdata[6];paired<=pwdata[5];ie<=pwdata[2];stream<=pwdata[1];force_long<=pwdata[3];auto_mode<=pwdata[4];end
   if(ack)begin ready<=0;fault<=0;end
   if(write && paddr==8)warm_setting<=pwdata[15:0];
   case(state)
    IDLE: if(begin_scan)begin
       slow<=requested_long;second<=0;pair_age<=0;
       sleep<=0;retried<=0;fault<=0;ready<=0;warm_left<=warm_setting-1;
       if(warm_setting==0)state<=SCAN;else if(warm_setting==1)state<=LAUNCH;else state<=WARM;
    end
    WAIT_PAIR,RESTART: if(second_start || state==RESTART)begin
       second<=second_start;if(!second_start)pair_age<=0;sleep<=0;warm_left<=warm_setting-1;
       if(warm_setting==0)state<=SCAN;else if(warm_setting==1)state<=LAUNCH;else state<=WARM;
    end
    WARM: if(warm_left==1)state<=LAUNCH;else warm_left<=warm_left-1;
    LAUNCH: state<=SCAN;
    SCAN: if(finished)begin
        if(failed && auto_mode && !slow)begin
          slow<=1;retried<=1;learned_short<=0;second<=0;pair_age<=0;
          if(paired)begin sleep<=1;state<=RESTART;end else state<=LAUNCH;
        end
        else begin
          sum<=0;pair_idx<=0;if(!second)safe_short<=1;fault<=failed;state<=POWERDOWN;
        end
    end
    POWERDOWN: begin sleep<=1;if(fault)state<=COMMIT;else state<=LOAD;end
    LOAD: begin
       if(a<=b || b==0 || a>=4096)begin fault<=1; state<=COMMIT;end
       else begin
         if(a>550 || b>200)safe_short<=0;
         quotient<={product_ab,8'b0};divisor<=a[11:0]-b[11:0];rem<=0;steps<=32;state<=DIVIDE;
       end
    end
    DIVIDE: begin
       quotient<=next_q;rem<=ge?trial-divisor:trial;steps<=steps-1;
       if(steps==1)begin
          sum<=next_sum;pair_idx<=pair_idx+1;
          if(pair_idx==3)state<=COMMIT;else state<=LOAD;
       end
    end
    COMMIT: if(paired && !second && !fault)begin
       first_score<=sum[33:2];state<=WAIT_PAIR;
    end else begin
       first_saved<=fault?0:(paired?first_score:sum[33:2]);
       buffered<=fault?0:samples; score<=fault?0:(paired?pair_sum[32:1]:sum[33:2]);ready<=1;
       learned_short<=!fault && safe_short && !retried;
       if(fault)stream<=0;
       state<=IDLE;
    end
    default:begin state<=IDLE;sleep<=1;stream<=0;end
   endcase
  end
 end
endmodule
