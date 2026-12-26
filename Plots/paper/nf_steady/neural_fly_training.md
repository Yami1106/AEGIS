# Neural-Fly training (DAIML) on seeds 400-415

681 training flights (seeds 400-413), 99 validation flights (seeds 414-415), 861623 samples at 100 Hz, 20000 iterations, alpha 0.1, windows of 0.5 s.

Residual force predicted over the next second after adapting a on the previous second (validation flights, RMS):

| Model | RMS error |
|---|---|
| Neural-Fly phi(x)^T a | 0.762 N |
| Constant force (mean of the last 0.1 s) | 0.790 N |
| Zero | 1.552 N |
