# Neural-Fly training (DAIML) on seeds 400-415

700 training flights (seeds 400-413), 100 validation flights (seeds 414-415), 1249382 samples at 100 Hz, 20000 iterations, alpha 0.1, windows of 0.5 s.

Residual force predicted over the next second after adapting a on the previous second (validation flights, RMS):

| Model | RMS error |
|---|---|
| Neural-Fly phi(x)^T a | 0.519 N |
| Constant force (mean of the last 0.1 s) | 0.470 N |
| Zero | 1.084 N |
