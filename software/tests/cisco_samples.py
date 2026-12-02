"""Realistic `lldpcli -f json show neighbors details` output for a Cisco Catalyst access port.

Shapes follow lldpd's source (client/display.c + json_writer.c "compact" mode):
- a tag holding only a value collapses to the plain string ("descr": "...")
- one-element arrays collapse to the element
- several neighbours on one interface -> "interface" becomes a list of {"eth0": {...}}

Content follows what the protocols carry:
- CDP (lldpd cdp.c): device id, port as the full interface name, native VLAN as "VLAN #n"
  (CDP has no VLAN names), no PoE unless the device itself requested power.
- LLDP from IOS-XE: short port id ("Gi1/0/24"), 802.3 MDI power TLV on PoE ports,
  LLDP-MED network policy (voice VLAN) only once the endpoint speaks LLDP-MED.
"""

CDP_ENTRY = {
    "via": "CDPv2", "rid": "1", "age": "0 day, 00:00:35",
    "chassis": {"SW-CAB3-01.corp.local": {
        "id": {"type": "local", "value": "SW-CAB3-01.corp.local"},
        "descr": "cisco C9200L-48P-4G Cisco IOS Software [Cupertino], Catalyst L3 Switch Software (CAT9K_LITE_IOSXE), Version 17.9.4",
        "mgmt-ip": "10.20.0.2",
        "capability": [{"type": "Bridge", "enabled": True}, {"type": "Router", "enabled": True}],
    }},
    "port": {"id": {"type": "ifname", "value": "GigabitEthernet1/0/24"}, "descr": "GigabitEthernet1/0/24"},
    "vlan": {"vlan-id": "20", "pvid": "yes", "value": "VLAN #20"},
}

LLDP_ENTRY = {
    "via": "LLDP", "rid": "1", "age": "0 day, 00:00:31",
    "chassis": {"SW-CAB3-01.corp.local": {
        "id": {"type": "mac", "value": "70:6b:b9:aa:bb:cc"},
        "descr": "Cisco IOS Software [Cupertino], Catalyst L3 Switch Software (CAT9K_LITE_IOSXE), Version 17.9.4",
        "mgmt-ip": "10.20.0.2",
        "capability": [{"type": "Bridge", "enabled": True}, {"type": "Router", "enabled": True}],
    }},
    "port": {
        "id": {"type": "ifname", "value": "Gi1/0/24"}, "descr": "GigabitEthernet1/0/24", "ttl": "120",
        "power": {"supported": "yes", "enabled": "yes", "paircontrol": "no",
                  "device-type": "PSE", "pairs": "signal", "class": "class 4"},
    },
}

# Same LLDP entry once NetProbe announces itself as an LLDP-MED endpoint (lldpd -M 1):
LLDP_MED_ENTRY = dict(LLDP_ENTRY, **{
    "lldp-med": {
        "device-type": "Network Connectivity Device",
        "capability": [{"type": "Capabilities", "available": "yes"}, {"type": "Policy", "available": "yes"},
                       {"type": "MDI/PSE", "available": "yes"}],
        "policy": [
            {"apptype": "Voice", "defined": "yes", "vlan": {"vid": "120"}, "priority": "Voice", "pcp": "5", "dscp": "46"},
            {"apptype": "Voice Signaling", "defined": "yes", "vlan": {"vid": "120"}, "priority": "Voice", "pcp": "3", "dscp": "24"},
        ],
        "poe": {"device-type": "PSE", "source": "Primary Power Source", "priority": "Low", "power": "15400"},
    },
})


# Shape of a real capture from a UniFi USW-Pro-48-PoE (port 12, NetProbe sending LLDP-MED);
# name, MAC and IP replaced with documentation values.
# LLDP only, no VLAN TLV, no 802.3 power TLV, LLDP-MED extended power 32 W.
UNIFI_ENTRY = {
    "via": "LLDP", "rid": "1", "age": "0 day, 00:01:20",
    "chassis": {"SW-LAB-48": {
        "id": {"type": "mac", "value": "00:00:5e:00:53:01"},
        "descr": "USW-Pro-48-PoE, 7.6.11.17272, Linux 3.6.5", "mgmt-ip": "192.0.2.3",
        "capability": [{"type": "Bridge", "enabled": True}, {"type": "Router", "enabled": True}],
    }},
    "port": {"id": {"type": "local", "value": "Port 12"}, "descr": "Port 12", "ttl": "120", "mfs": "9216"},
    "lldp-med": {
        "device-type": "Network Connectivity Device",
        "capability": [{"type": "Capabilities", "available": "yes"}, {"type": "Policy", "available": "yes"},
                       {"type": "MDI/PSE", "available": "yes"}],
        "poe": {"device-type": "PSE", "source": "Primary Power Source", "priority": "low", "power": "32000"},
    },
}


def lldpcli(*entries):
    if len(entries) == 1:
        return {"lldp": {"interface": {"eth0": entries[0]}}}
    return {"lldp": {"interface": [{"eth0": e} for e in entries]}}


CASES = {
    "CDP only (LLDP off on the switch - IOS-XE default)": lldpcli(CDP_ENTRY),
    "CDP + LLDP (lldp run), NetProbe not MED": lldpcli(CDP_ENTRY, LLDP_ENTRY),
    "CDP + LLDP-MED (NetProbe sends MED)": lldpcli(CDP_ENTRY, LLDP_MED_ENTRY),
    "UniFi USW-Pro-48-PoE (real capture)": lldpcli(UNIFI_ENTRY),
}
