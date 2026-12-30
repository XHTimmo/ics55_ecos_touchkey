// 50 MHz. Four pairs, one extra dead cycle after each drive window.
// Long mode adds integer 10 us periods, preserving phase at 100 kHz and 1 MHz.
module touch_burst(input logic clk,reset_n,start,long_mode,extended,cmp_async,
 output logic [2:0] en_n, output logic discharge,busy,done,fault,
 output logic [127:0] samples);
  logic [2:0] index;
  logic [11:0] ticks;
  logic slow_scan,seen,previous_high;
  (* ASYNC_REG="TRUE" *) logic meta,sync;
  // Extended range adds 40 us to slow and 10 us to fast measurements.
  // The APB wrapper keeps extended stable throughout both scans.
  wire [11:0] extra=(slow_scan?12'd500:12'd0)+(extended?(index[0]?12'd500:12'd2000):12'd0);
  wire [11:0] duration=(index[0]?12'd240:12'd650)+extra;
  wire [11:0] gap=(index[0]?(index==3?12'd407:12'd395):12'd730)+extra;
  wire driving=busy && ticks>=100 && ticks<100+duration;
  // Registered control signals avoid combinational glitches on the analog pins.
  always_ff @(posedge clk or negedge reset_n) begin
    if(!reset_n) begin
      busy<=0;done<=0;fault<=0;samples<=0;index<=0;ticks<=0;
      slow_scan<=0;seen<=0;previous_high<=0;meta<=0;sync<=0;en_n<=7;discharge<=1;
    end else begin
      meta<=cmp_async;sync<=meta;previous_high<=driving && sync;done<=0;
      if(!busy) begin
        if(start)begin busy<=1;fault<=0;samples<=0;index<=0;ticks<=0;seen<=0;slow_scan<=long_mode;end
      end else begin
        ticks<=ticks+1;
        if(ticks==89)discharge<=0;
        if(ticks==99)en_n<=index[0]?3'b011:3'b110;
        if(driving && sync && previous_high && !seen)begin
          if(ticks<=102)fault<=1;
          else samples[index*16+:16]<=ticks-102; // two sync stages plus one confirmation
          seen<=1;
        end
        if(ticks==99+duration)en_n<=7;
        if(ticks==100+duration)begin
          discharge<=1;
          if(!seen)fault<=1;
          if(index==7 || !seen || fault)begin busy<=0;done<=1;end
        end
        if(ticks==gap+89)begin ticks<=90;discharge<=0;index<=index+1;seen<=0;end
      end
    end
  end
endmodule
