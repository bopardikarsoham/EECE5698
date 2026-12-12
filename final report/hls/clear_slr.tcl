# clear_slr.tcl: place_design pre-hook. Removes every SLR property on the decoder kernel's
# top cells so the placer may spread it over all three SLRs (single-SLR placement does not route at d >= 7).
foreach c [get_cells -quiet {level0_i/ulp/par_decoder_1 level0_i/ulp/par_decoder_1/inst}] {
  foreach p [list_property $c] {
    if {[string match -nocase *SLR* $p]} {
      puts "SLRHOOK: $c $p = [get_property -quiet $p $c]"
      if {[catch {reset_property $p $c} e]} { catch {set_property $p {} $c} e2; puts "SLRHOOK: reset failed ($e), set-empty: [get_property -quiet $p $c]" }
    }
  }
}
puts "SLRHOOK: done"
