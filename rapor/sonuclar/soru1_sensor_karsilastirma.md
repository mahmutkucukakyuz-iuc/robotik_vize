# Soru 1: sanal sensor dugumu ile Gazebo C++ eklentisinin karsilastirmasi

Ayni simulasyonda (yerlesim_1, sensor_source:=gazebo, survey_only:=true) Gazebo eklentisi `/gripper_tip/*`,
sanal sensor dugumu ayni anda `/gripper_tip_node/*` konularina yayinladi. Ornekler simulasyon zamaninda en yakin
zamanla eslestirildi (en fazla 30 ms fark).

| Taraf | Buyukluk | Eslesen ornek | Ortalama mutlak fark | %95 mutlak fark | En buyuk mutlak fark |
|---|---|---|---|---|---|
| left | ideal_temperature [C] | 2788 | 0.074 | 0.181 | 12.422 |
| left | distance [mm] | 1187 | 0.524 | 3.071 | 5.107 |
| left | contact [-] | 2788 | 0.004 | 0.000 | 1.000 |
| left | adc [LSB] | 2788 | 0.953 | 2.000 | 102.000 |
| right | ideal_temperature [C] | 2788 | 0.074 | 0.182 | 12.597 |
| right | distance [mm] | 1187 | 0.525 | 3.083 | 5.130 |
| right | contact [-] | 2788 | 0.004 | 0.000 | 1.000 |
| right | adc [LSB] | 2788 | 0.992 | 2.000 | 100.000 |

Not: mesafe yalniz 50 mm altindaki ornekler icin karsilastirildi. Eklenti 1 ms fizik adiminda, dugum 100 Hz
ve TF (joint_states, ~gecikmeli) ile calistigi icin hareket sirasinda kucuk farklar beklenir.
