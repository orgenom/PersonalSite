+++
title = "BlockchainMC"
summary = "A blockchain simulator with delegated proof of stake, built as a class final project."
year = 2023
stack = ["Python", "Tkinter"]
status = "archived"
tier = "lab"
featured = false
order = 130
atlas = "blockchainmc"
repo_url = "https://github.com/orgenom/BlockchainMC"
+++

## problem

A team final project for a blockchain class, three of us: build a working chain and a consensus scheme from scratch, and show it running.

## build

A hundred simulated nodes, each with a reputation balance and its own copy of the chain. Every round the nodes vote, weighted by reputation, and the top five become miners. Each miner pulls orders from a shared mempool (purchases from a catalogue of industrial supplies), packs them ten to a block and links blocks by SHA-256 hashes. Some miners are dishonest on purpose: they skip the previous block's hash. Consensus then takes the longest valid chain, hands it to every miner, and docks reputation from anyone whose chain fails validation. State is saved between rounds, and a Tkinter window shows the chain, any block and any node.

## features

- Delegated proof of stake with reputation-weighted voting
- Hash-linked blocks with chain validation
- Dishonest miners, caught and penalised by consensus
- Tkinter viewer for the chain, blocks and nodes
