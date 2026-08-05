#include "contiki.h"
#include "sys/node-id.h"
#include "sys/energest.h"
#include "lib/random.h"
#include "net/ipv6/simple-udp.h"
#include "net/routing/routing.h"
#include <stdio.h>
#include <string.h>

#define UDP_CLIENT_PORT 8764
#define UDP_SERVER_PORT 8765

PROCESS(sybil_node_process, "Fog-DFL Sybil UDP behavior node");
AUTOSTART_PROCESSES(&sybil_node_process);

static struct simple_udp_connection udp_conn;

static const char *label_for_node(unsigned id) {
  unsigned bucket = id % 20;
  if(bucket < 10) return "honest";
  if(bucket < 15) return "low_risk_sybil";
  return "high_risk_sybil";
}

static const char *attack_for_node(unsigned id) {
  unsigned bucket = id % 20;
  if(bucket < 10) return "none";
  if(bucket < 12) return "spammer";
  if(bucket < 14) return "evasive";
  if(bucket < 15) return "stealth";
  if(bucket < 18) return "flooder";
  if(bucket < 19) return "mimicry";
  return "stealth";
}

PROCESS_THREAD(sybil_node_process, ev, data)
{
  static struct etimer timer;
  static unsigned sequence;
  static char payload[420];
  static uip_ipaddr_t destination;
  PROCESS_BEGIN();

  simple_udp_register(&udp_conn, UDP_CLIENT_PORT, NULL, UDP_SERVER_PORT, NULL);
  sequence = 0;
  etimer_set(&timer, CLOCK_SECOND + (random_rand() % CLOCK_SECOND));

  while(1) {
    PROCESS_WAIT_EVENT_UNTIL(etimer_expired(&timer));
    if(NETSTACK_ROUTING.node_is_reachable() &&
       NETSTACK_ROUTING.get_root_ipaddr(&destination)) {
      const char *label = label_for_node(node_id);
      const char *attack = attack_for_node(node_id);
      unsigned high = (node_id % 20) >= 15;
      unsigned sybil = (node_id % 20) >= 10;
      unsigned latency = high ? 90 + (random_rand() % 80) : 18 + (random_rand() % 40);
      unsigned size = 80 + (random_rand() % 280);
      unsigned energy = sybil ? 55 + (random_rand() % 45) : 20 + (random_rand() % 35);
      unsigned overlap = sybil ? 5 + (random_rand() % 40) : 55 + (random_rand() % 40);
      unsigned enr = sybil ? 5 + (random_rand() % 45) : 65 + (random_rand() % 34);
      unsigned burst = sybil ? 65 + (random_rand() % 30) : 10 + (random_rand() % 30);

      snprintf(
        payload, sizeof(payload),
        "{\"timestamp\":%lu,\"device_id\":\"cooja_node_%u\","
        "\"true_label\":\"%s\",\"attack\":\"%s\",\"direction\":\"sent\","
        "\"protocol\":\"%s\",\"peer_id\":\"border_router\","
        "\"payload_size\":%u,\"latency_ms\":%u,\"energy\":%u,"
        "\"peer_overlap_ratio\":0.%02u,\"enr_similarity\":0.%02u,"
        "\"message_burstiness\":0.%02u,\"sequence\":%u,"
        "\"energest_cpu\":%lu,\"energest_lpm\":%lu,"
        "\"energest_tx\":%lu,\"energest_rx\":%lu}",
        (unsigned long)clock_seconds(), node_id, label, attack,
        high ? "discovery" : "mqtt", size, latency, energy,
        overlap, enr, burst, sequence++,
        (unsigned long)energest_type_time(ENERGEST_TYPE_CPU),
        (unsigned long)energest_type_time(ENERGEST_TYPE_LPM),
        (unsigned long)energest_type_time(ENERGEST_TYPE_TRANSMIT),
        (unsigned long)energest_type_time(ENERGEST_TYPE_LISTEN)
      );
      simple_udp_sendto(&udp_conn, payload, strlen(payload), &destination);
    }

    etimer_reset_with_new_interval(
      &timer,
      ((node_id % 20) >= 10) ? CLOCK_SECOND / 2 + 1 : CLOCK_SECOND * 2
    );
  }
  PROCESS_END();
}
