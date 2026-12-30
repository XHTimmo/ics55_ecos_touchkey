`timescale 1ns/1ps
module soc_tb;
  reg clk=0, reset_n=0, access=0;
  always #10 clk=~clk;
  wire valid, trap, irq, pready, pslverr, discharge, sleep;
  wire [31:0] addr, wdata, prdata, eoi;
  wire [3:0] strb;
  wire [2:0] en_n;
  wire ram = addr[31:16]==0;
  wire psel = valid && addr[31:8]==24'h400000;
  wire exit_port = addr==32'h40001000;
  wire ready = valid && (ram || exit_port || (psel && access && pready));
  reg [31:0] mem[0:16383];
  wire [31:0] rdata = ram ? mem[addr[15:2]] : prdata;
  picorv32 #(.ENABLE_IRQ(1), .ENABLE_IRQ_QREGS(0), .LATCHED_IRQ(0),
             .COMPRESSED_ISA(0), .ENABLE_FAST_MUL(0), .ENABLE_DIV(0)) cpu(
    .clk(clk),.resetn(reset_n),.trap(trap),.mem_valid(valid),.mem_ready(ready),
    .mem_addr(addr),.mem_wdata(wdata),.mem_wstrb(strb),.mem_rdata(rdata),
    .irq({23'b0,irq,8'b0}),.eoi(eoi),.pcpi_wr(1'b0),.pcpi_rd(32'b0),
    .pcpi_wait(1'b0),.pcpi_ready(1'b0));
  reg cmp_async=0;
  touch_apb dut(.clk(clk),.reset_n(reset_n),.psel(psel),.penable(access),
    .pwrite(|strb),.paddr(addr[7:0]),.pwdata(wdata),.prdata(prdata),
    .pready(pready),.pslverr(pslverr),.irq(irq),.cmp_async(cmp_async),
    .en_n(en_n),.sleep(sleep),.discharge(discharge));

  integer shots=0, acks=0, entries=0, age=0, i;
  reg last_eoi=0;
  // Comparator delay from the first two distinct B7 replay vectors.
  // Scan 39 deliberately withholds the comparator, including any retry.
  wire pressed = shots>=33 && shots<=35;
  always @(negedge clk) begin
    if (en_n==7) age=0; else age=age+1;
    // Synthetic recovery exceeds even the normal long window (1150 clocks).
    if (shots==40) cmp_async = age >= (en_n==6 ? 1500 : 375);
    else cmp_async = shots!=39 && age >= (en_n==6 ? (pressed?563:549) : (pressed?142:139));
  end
  always @(posedge clk) if (reset_n) begin
    access <= psel && !access;
    last_eoi <= eoi[8];
    if (eoi[8] && !last_eoi) entries=entries+1;
    if (trap || pslverr || (valid && !(ram || exit_port || psel)))
      $fatal(1,"bus fault/trap addr=%h shots=%d",addr,shots);
    if (valid && ram)
      for (i=0;i<4;i=i+1) if(strb[i]) mem[addr[15:2]][8*i+:8]<=wdata[8*i+:8];
    if (psel && access && |strb) begin
      if (strb!=15) $fatal(1,"partial MMIO");
      if (addr[7:0]==0 && wdata[0]) begin
        shots=shots+1;
        if (wdata !== (shots==1 ? 49 : shots==40 ? 117 : 53)) $fatal(1,"CTRL %h",wdata);
      end
      if (addr[7:0]==4 && wdata==1) begin
        if (irq !== (shots>1)) $fatal(1,"wrong IRQ at ACK");
        acks=acks+1;
        if (shots==32 || shots==35 || shots==38 || shots>=39)
          $display("shot=%0d score_q8=%0d fault=%b irq=%b",shots,dut.score,dut.fault,irq);
      end
    end
    if (valid && exit_port) begin
      if (wdata!==0 || strb!==15 || shots!=40 || acks!=40 || entries!=39 || irq!==0)
        $fatal(1,"firmware=%h shots=%d acks=%d entries=%d",wdata,shots,acks,entries);
      $display("PASS RV32I: 40 shots, 39 IRQ returns, calibration, press, release, fault, extended recovery");
      $finish;
    end
  end
  initial begin
    for (i=0;i<16384;i=i+1) mem[i]=0;
    $readmemh("build/soc/image.hex",mem);
    #95 reset_n=1;
    repeat(1500000) @(posedge clk);
    $fatal(1,"timeout shots=%d entries=%d addr=%h",shots,entries,addr);
  end
endmodule
