primary_clocks = '''
create_clock -name CLK_clk -period 20 [get_ports clk]
'''
generated_clocks = '''
'''
clock_groups = '''
'''
io_constraints = '''
'''
timing_exceptions = '''
# Async signal goes to first synchronizer stage. Reset deassertion requires system review.
set_false_path -from [get_ports cmp_async]
set_false_path -from [get_ports reset_n]
'''
