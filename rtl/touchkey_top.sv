// Integration view. Supply the touchcore macro separately at chip assembly.
// RESET_N must deassert synchronously to clk. The sense input requires IO protection.
module touchkey_top (
    input  wire        clk, reset_n, psel, penable, pwrite,
    input  wire [7:0]  paddr,
    input  wire [31:0] pwdata,
    output wire [31:0] prdata,
    output wire        pready, pslverr, irq,
    inout  wire        sense, avdd, vss
);
    wire [2:0] en_n;
    wire discharge, sleep, cmp_async;
    touch_apb u_apb (
        .clk(clk), .reset_n(reset_n), .psel(psel), .penable(penable),
        .pwrite(pwrite), .paddr(paddr), .pwdata(pwdata), .prdata(prdata),
        .pready(pready), .pslverr(pslverr), .irq(irq), .cmp_async(cmp_async),
        .en_n(en_n), .discharge(discharge), .sleep(sleep)
    );
    touchcore u_afe (
        .sense(sense), .vdd(avdd), .vss(vss), .rst(discharge), .en1(en_n[0]),
        .en2(en_n[1]), .en4(en_n[2]), .out(cmp_async), .sleep(sleep)
    );
endmodule
