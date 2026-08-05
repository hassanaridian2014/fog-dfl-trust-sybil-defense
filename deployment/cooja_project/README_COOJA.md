# Cooja / Contiki-NG RPL-UDP deployment

The CNN and trust models run at the fog layer. Cooja motes send actual RPL/UDP
packets to a Cooja border-router mote. The border router prints received raw
JSON events; the secure bridge forwards them to Mosquitto.

1. Copy `cooja_project` to `contiki-ng/examples/fog-dfl-sybil`.
2. Start Cooja:
   `cd contiki-ng/tools/cooja && ./gradlew run`
3. Create a simulation using a Cooja-compatible mote platform.
4. Add **one** mote compiled from `fog-border-router.c`.
5. Add the required device motes compiled from `sybil-node.c`.
6. Open the **Test Log** plugin and save its output as `COOJA.testlog`.
7. Start the deployment services from the parent folder.
8. Run:
   `python cooja_log_to_mqtt.py /absolute/path/COOJA.testlog`
9. After the run, calculate packet-delivery and Energest summaries:
   `python cooja_project/cooja_metrics.py --events cooja_raw_events.csv`

The fog runtime buffers seven received events per device, extracts the same 16
features, runs raw DFL, RF evidence, full proposed framework prediction, seven-evidence
trust, Merkle proof verification and optional blockchain submission.

The log bridge is connected to packets received by the Cooja RPL root, not to
synthetic feature rows. Sequence gaps provide an estimated packet-delivery
ratio for the Cooja network.
