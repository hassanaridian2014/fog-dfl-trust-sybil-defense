#include "contiki.h"
#include "net/ipv6/simple-udp.h"
#include "net/routing/routing.h"
#include <stdio.h>

#define UDP_CLIENT_PORT 8764
#define UDP_SERVER_PORT 8765

PROCESS(fog_border_router_process, "Fog-DFL RPL UDP border router");
AUTOSTART_PROCESSES(&fog_border_router_process);

static struct simple_udp_connection udp_conn;

static void receiver(
  struct simple_udp_connection *connection,
  const uip_ipaddr_t *source_addr,
  uint16_t source_port,
  const uip_ipaddr_t *dest_addr,
  uint16_t dest_port,
  const uint8_t *data,
  uint16_t data_len
) {
  printf("%.*s\n", data_len, (const char *)data);
}

PROCESS_THREAD(fog_border_router_process, ev, data)
{
  PROCESS_BEGIN();
  NETSTACK_ROUTING.root_start();
  simple_udp_register(
    &udp_conn, UDP_SERVER_PORT, NULL, UDP_CLIENT_PORT, receiver
  );
  printf("Fog-DFL border router ready on UDP %u\n", UDP_SERVER_PORT);
  while(1) {
    PROCESS_YIELD();
  }
  PROCESS_END();
}
