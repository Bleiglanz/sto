# 0002: Connect to SAP only through its REST APIs

- Status: accepted
- Date: 2026-12-03
- Requirements that force this decision: SRD-337, SRD-336, SRD-051 to SRD-057, SRD-036 (Obsolete)

## Context

SAP is the ERP system of every customer installation (SYS-005). The source
catalogue left the interface technology open (IM-09) and listed running inside
the SAP landscape as an option in doubt (AD-03). The project owner decided both
on 2026-12-03 (QST-036).

## Decision

The Service is a stand-alone application and connects to SAP only through the
REST APIs of SAP S/4HANA. Running inside the SAP landscape (SRD-036) is
Obsolete.

## Alternatives considered

- Run inside the SAP landscape or on SAP's extension platform: rejected; the
  Service is a stand-alone Rust application (SRD-325, SRD-331, SRD-332).
- RFC/BAPI or IDoc interfaces: not used; they need SAP-specific client
  libraries and are not REST.
- Direct access to the HANA database: not used (ASM-007 states the reading
  of "REST API" as the service APIs of S/4HANA).

## Consequences

- The SAP connector keeps one stable interface towards the other components
  (SRD-336); per installation only the configuration of the REST endpoints
  differs.
- Each customer's S/4HANA must expose the required APIs. Which APIs, and the
  release, remain open (QST-003).
- If a customer runs an SAP system without these APIs, this decision has to be
  revisited.
