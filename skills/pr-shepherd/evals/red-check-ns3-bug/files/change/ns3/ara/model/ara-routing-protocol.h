// Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
// SPDX-License-Identifier: MIT OR GPL-2.0-only
#pragma once
#include "ns3/object.h"
#include "ns3/traced-value.h"

namespace ns3::ara
{
class RoutingProtocol : public Object
{
  public:
    static TypeId GetTypeId();
    /// Entries in the pheromone table, for a trace sink.
    uint32_t GetTableSize() const { return m_tableSize; }

  private:
    uint32_t m_seqno{0};
    TracedValue<uint32_t> m_tableSize{0};
};
} // namespace ns3::ara
