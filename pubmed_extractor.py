import pandas as pd
import time
import csv
import re
import os
from Bio import Entrez
from datetime import datetime

# REQUIRED: Set your email (NCBI requirement)
Entrez.email = "jani.engine5@gmail.com"  # Replace with your real email

class PubMedSignatureMiner:
    def __init__(self):
        # Simplified and more robust regex patterns
        self.signature_patterns = [
            r'\b(SBS|DBS|ID|CN|SV)([0-9]+[a-z]?)\b',  # Matches SBS1, ID3, CN10, etc.
            r'\b(RNA-SBS)\b'                         # Matches RNA-SBS
        ]
        self.factor_keywords = {
            'environmental': ['pollution', 'pollutant', 'exposure', 'contamination', 'exposome'],
            'tobacco': ['tobacco', 'smoking', 'cigarette', 'nicotine', 'PAH', 'benzo[a]pyrene', 'BaP'],
            'uv': ['UV', 'ultraviolet', 'solar', 'sunlight', 'radiation'],
            'chemicals': ['chemical', 'carcinogen', 'mutagen', 'toxin', 'pesticide', 'asbestos', 'vinyl chloride', 'dioxins'],
            'chemotherapy': ['cisplatin', 'temozolomide', 'cyclophosphamide', 'chemotherapy'],
            'metals': ['heavy metal', 'arsenic', 'lead', 'cadmium', 'mercury', 'chromium'],
            'air_pollution': ['PM2.5', 'PM10', 'particulate', 'air pollution', 'smog', 'ozone', 'NO2'],
            'food_toxins': ['aflatoxin', 'aristolochic', 'mycotoxin', 'food contamination'],
            'dna_adducts': ['DNA adduct', 'covalent binding'],
            'oxidative': ['oxidative stress', 'ROS', 'reactive oxygen', '8-oxoguanine'],
            'epigenetics': ['epigenetic', 'methylation', 'histone', 'chromatin'],
            'analysis_methods': ['exposure score', 'predictive model', 'pathway analysis', 'drug response', 'DNA repair', 'genotoxicity', 'molecular epidemiology']
        }
        self.signature_ranges = {
            'SBS': 99, 'DBS': 78, 'ID': 25, 'CN': 25, 'SV': 10
        }

    def generate_comprehensive_queries(self):
        """Create broad, overlapping queries for literature mining"""
        queries = set()
        base_concepts = [
            '(mutational signature OR COSMIC signature OR signature analysis)',
            '(mutagenesis OR genotoxicity OR DNA damage)',
            '(exposome OR "environmental exposure" OR pollutant)'
        ]
        all_factors = list(set(kw for sublist in self.factor_keywords.values() for kw in sublist))

        # Type 1: Broad concepts + specific factors
        for concept in base_concepts:
            for factor in all_factors:
                queries.add(f'({concept}) AND "{factor}"')

        # Type 2: Specific signature numbers + general environmental terms
        for sig_type, max_num in self.signature_ranges.items():
            for i in range(1, max_num + 1):
                queries.add(f'"{sig_type}{i}" AND (environmental OR exposure OR pollutant OR etiology OR cause)')
        
        print(f"Generated {len(queries)} unique queries.")
        return list(queries)

    def search_pubmed_batch(self, queries, max_per_query=50, delay=0.2):
        all_pmids = set()
        for i, query in enumerate(queries):
            try:
                print(f"[{i+1}/{len(queries)}] Searching: {query[:70]}...")
                handle = Entrez.esearch(db='pubmed', term=query, retmax=max_per_query, sort='relevance')
                results = Entrez.read(handle)
                pmids = set(results['IdList'])
                all_pmids.update(pmids)
                time.sleep(delay)
            except Exception as e:
                print(f"Error during search for query '{query}': {e}")
        return list(all_pmids)

    def fetch_article_details(self, pmid_list, batch_size=100):
        articles = []
        for i in range(0, len(pmid_list), batch_size):
            batch_pmids = pmid_list[i:i+batch_size]
            try:
                handle = Entrez.efetch(db='pubmed', id=','.join(batch_pmids), retmode='xml')
                records = Entrez.read(handle)
                for rec in records['PubmedArticle']:
                    article = self.parse_article_record(rec)
                    if article:
                        articles.append(article)
                print(f"Fetched details for {len(articles)}/{len(pmid_list)} articles...")
                time.sleep(0.1)
            except Exception as e:
                print(f"Error fetching article details: {e}")
        return articles

    def parse_article_record(self, rec):
        try:
            citation = rec['MedlineCitation']
            art = citation['Article']
            pmid = citation['PMID']
            title = art.get('ArticleTitle', '')
            
            authors_list = [a.get('LastName', '') for a in art.get('AuthorList', []) if a.get('LastName')]
            authors = ', '.join(authors_list[:3]) + (' et al.' if len(authors_list) > 3 else '')
            
            pub_date = art.get('Journal', {}).get('JournalIssue', {}).get('PubDate', {})
            year = pub_date.get('Year', 'Unknown')
            
            abstract_parts = art.get('Abstract', {}).get('AbstractText', [])
            abstract = ' '.join(str(p) for p in abstract_parts) if isinstance(abstract_parts, list) else str(abstract_parts)
            
            journal = art.get('Journal', {}).get('Title', 'Unknown')
            
            return {'pmid': str(pmid), 'title': title, 'authors': authors, 'year': year, 'journal': journal, 'abstract': abstract}
        except Exception as e:
            print(f"Error parsing record: {e}")
            return None

    def get_context_snippet(self, text, term1, term2):
        """Extracts a sentence containing both terms."""
        sentences = re.split(r'(?<=[.!?])\s+', text)
        for sentence in sentences:
            if term1.lower() in sentence.lower() and term2.lower() in sentence.lower():
                return sentence.strip()
        return text[:250] + '...' # Fallback to first 250 chars

    def extract_signature_factors(self, articles):
        findings = []
        for art in articles:
            text_to_search = (art['title'] + ' ' + art['abstract']).lower()
            
            # Find all signature mentions
            signature_mentions = set()
            for pattern in self.signature_patterns:
                matches = re.findall(pattern, text_to_search, re.IGNORECASE)
                for match in matches:
                    if isinstance(match, tuple):
                        signature_mentions.add("".join(match).upper())
                    else:
                        signature_mentions.add(match.upper())
            
            if not signature_mentions:
                continue

            # Find all factor mentions
            factors_found = set()
            for category, keywords in self.factor_keywords.items():
                for kw in keywords:
                    if kw.lower() in text_to_search:
                        factors_found.add((category, kw))

            # Create a finding for each combination
            for sig in signature_mentions:
                for cat, kw in factors_found:
                    findings.append({
                        'Signature': sig,
                        'Associated Factor': kw,
                        'Category': cat,
                        'Reference': f"PMID:{art['pmid']} | {art['authors']} ({art['year']})",
                        'Title': art['title'],
                        'Journal': art['journal'],
                        'Snippet': self.get_context_snippet(art['abstract'], sig, kw)
                    })
        return findings

    def run_full_search(self, output_csv='results/mutational_signatures_env_factors.csv'):
        print(f"--- Starting PubMed Signature Miner at {datetime.now()} ---")
        queries = self.generate_comprehensive_queries()
        pmids = self.search_pubmed_batch(queries)
        print(f"\nFound {len(pmids)} unique PMIDs.")
        
        if not pmids:
            print("No articles found. Exiting.")
            return

        articles = self.fetch_article_details(pmids)
        print(f"\nFetched {len(articles)} complete article details.")
        
        findings = self.extract_signature_factors(articles)
        print(f"\nExtracted {len(findings)} potential signature-factor associations.")

        if not findings:
            print("No associations found. Exiting.")
            return

        # Create output directory if it doesn't exist
        output_dir = os.path.dirname(output_csv)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            
        # Use pandas to save to CSV - this is more robust
        df = pd.DataFrame(findings)
        # Reorder columns for better readability
        df = df[['Signature', 'Associated Factor', 'Category', 'Reference', 'Title', 'Journal', 'Snippet']]
        df.to_csv(output_csv, index=False, quoting=csv.QUOTE_ALL)
        
        print(f"\n--- Results saved to {output_csv} ---")
        print(f"--- Completed at {datetime.now()} ---")

if __name__ == "__main__":
    miner = PubMedSignatureMiner()
    miner.run_full_search()