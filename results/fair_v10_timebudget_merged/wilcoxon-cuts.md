# Wilcoxon (Pratt, one-sided alternative that the first method has smaller instance-mean RPD)
Paired on the 28 EX instance means; jobset-grouped uses the 7 jobset means (average of 4 layouts).
Better/tie/worse counts are for the first method versus the second.

## T=10s
  TR-LNS  vs LNS      mean 14/2/12  p=0.414333  jobset-grouped p=0.46875  best 3/21/4
  TR-LNS  vs GA       mean 24/1/3  p=5.25136e-06  jobset-grouped p=0.0078125  best 8/15/5
  TR-LNS  vs V2       mean 15/4/9  p=0.174778  jobset-grouped p=0.53125  best 4/21/3
  LNS     vs TR-LNS   mean 12/2/14  p=0.585667  jobset-grouped p=0.59375  best 4/21/3
  LNS     vs GA       mean 24/2/2  p=5.83179e-06  jobset-grouped p=0.0078125  best 8/15/5
  LNS     vs V2       mean 13/7/8  p=0.178986  jobset-grouped p=0.40625  best 3/21/4
  V2      vs LNS      mean 8/7/13  p=0.821014  jobset-grouped p=0.65625  best 4/21/3
  V2      vs TR-LNS   mean 9/4/15  p=0.825222  jobset-grouped p=0.53125  best 3/21/4

## T=30s
  TR-LNS  vs LNS      mean 11/3/14  p=0.842034  jobset-grouped p=0.851562  best 2/21/5
  TR-LNS  vs GA       mean 27/0/1  p=7.45058e-09  jobset-grouped p=0.0078125  best 6/18/4
  TR-LNS  vs V2       mean 13/1/14  p=0.236573  jobset-grouped p=0.289062  best 3/24/1
  LNS     vs TR-LNS   mean 14/3/11  p=0.157966  jobset-grouped p=0.1875  best 5/21/2
  LNS     vs GA       mean 27/0/1  p=7.45058e-09  jobset-grouped p=0.0078125  best 6/20/2
  LNS     vs V2       mean 17/4/7  p=0.0348452  jobset-grouped p=0.1875  best 5/21/2
  V2      vs LNS      mean 7/4/17  p=0.965155  jobset-grouped p=0.851562  best 2/21/5
  V2      vs TR-LNS   mean 14/1/13  p=0.763427  jobset-grouped p=0.765625  best 1/24/3

## T=60s
  TR-LNS  vs LNS      mean 6/6/16  p=0.991127  jobset-grouped p=0.960938  best 1/22/5
  TR-LNS  vs GA       mean 28/0/0  p=3.72529e-09  jobset-grouped p=0.0078125  best 7/18/3
  TR-LNS  vs V2       mean 12/6/10  p=0.182779  jobset-grouped p=0.109375  best 6/21/1
  LNS     vs TR-LNS   mean 16/6/6  p=0.00887318  jobset-grouped p=0.0546875  best 5/22/1
  LNS     vs GA       mean 28/0/0  p=3.72529e-09  jobset-grouped p=0.0078125  best 6/22/0
  LNS     vs V2       mean 16/4/8  p=0.0106001  jobset-grouped p=0.0546875  best 7/20/1
  V2      vs LNS      mean 8/4/16  p=0.9894  jobset-grouped p=0.960938  best 1/20/7
  V2      vs TR-LNS   mean 10/6/12  p=0.817221  jobset-grouped p=0.921875  best 1/21/6

## TTT after 60s (counted in horizon TTT, not in the 60s cut)
- V2 ('Jobset02', 'Layout3', 7, 60.217407850999734, 68.0, 67.0, 60.2298)
- V2 ('Jobset02', 'Layout3', 8, 60.103256547001365, 68.0, 67.0, 60.1891)
- V2 ('Jobset09', 'Layout1', 5, 60.092968080192804, 83.0, 82.0, 60.215)
- TR-LNS ('Jobset04', 'Layout4', 7, 60.08333683386445, 81.0, 80.0, 60.2426)

