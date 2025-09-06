# PubMed Signature Miner

PubMed Signature Miner is a Python tool for systematically searching the PubMed database to find potential associations between known mutational signatures (from COSMIC) and various environmental factors, chemicals, and exposures.

## Features

- **Comprehensive Query Generation**: Automatically generates hundreds of search queries based on known signature prefixes (SBS, DBS, ID, etc.) and a wide range of factor keywords.
- **PubMed Integration**: Uses the Biopython library to interface directly with the NCBI PubMed API (Entrez).
- **Article Processing**: Fetches article details (title, abstract, authors, etc.) for all found PMIDs.
- **Association Extraction**: Scans the text of fetched articles to identify co-occurrences of signatures and factors.
- **CSV Output**: Saves all potential associations into a structured CSV file for easy analysis, including the signature, factor, and a snippet of context from the abstract.

## Installation & Setup

This project uses `uv` for environment and package management.

1.  **Clone the repository:**
    ```bash
    git clone <your-repository-url>
    cd pubmed_miner
    ```

2.  **Sync the environment:**
    ```bash
    uv sync
    ```

3.  **Configure Your Email:**
    Before running the script, you **must** set your email address inside `pubmed_extractor.py`. This is a requirement for using the NCBI API.

    ```python
    # pubmed_extractor.py
    Entrez.email = "your.email@example.com"  # <--- CHANGE THIS
    ```

## Usage

To run the full pipeline (query, search, fetch, and extract), execute the script using `uv`:

```bash
uv run pubmed_extractor.py
```

The script will print its progress to the console and save the results upon completion.

## Output

The script generates a CSV file located at `results/mutational_signatures_env_factors.csv`. The columns include:

- **Signature**: The mutational signature found (e.g., SBS4).
- **Associated Factor**: The keyword found in the same article (e.g., smoking).
- **Category**: The general category for the factor (e.g., tobacco).
- **Reference**: The PMID, authors, and year of the publication.
- **Title**: The article title.
- **Journal**: The journal of publication.
- **Snippet**: A sentence from the abstract containing both the signature and the factor, providing immediate context.
