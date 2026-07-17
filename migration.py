import os
import requests
import subprocess
import json
import logging
import csv

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

"""
Hardcoded sensitive information
BITBUCKET_API_TOKEN: Bitbucket API token (Personal Access Token) - replaces deprecated app password
"""
BITBUCKET_USERNAME = ""
BITBUCKET_API_TOKEN = ""  # Bitbucket API token (Personal Access Token)
BITBUCKET_WORKSPACE = ""
GITHUB_ORG = ""
GITHUB_PAT = ""

# CSV file name variable (Repo should be in the same folder as the script)
CSV_FILE_NAME = "repos_to_migrate.csv"

# Function to read repository list from a CSV file
def read_repos_from_csv(csv_file):
    repos = []
    with open(csv_file, mode='r') as file:
        csv_reader = csv.reader(file)
        for row in csv_reader:
            repos.append(row[0])
    return repos

def create_github_repo(repo):
    logging.info(f"Creating repository {repo} on GitHub...")
    create_repo_url = f"https://api.github.com/orgs/{GITHUB_ORG}/repos"
    create_repo_payload = json.dumps({"name": repo, "private": True})
    response = requests.post(create_repo_url, headers={"Authorization": f"token {GITHUB_PAT}", "Accept": "application/vnd.github.v3+json"}, data=create_repo_payload)
    response.raise_for_status()

def clone_repo(repo):
    logging.info(f"Cloning repository: {repo}")
    # Use Bitbucket API token for authentication
    subprocess.run(["git", "clone", "--mirror", f"https://{BITBUCKET_USERNAME}:{BITBUCKET_API_TOKEN}@bitbucket.org/{BITBUCKET_WORKSPACE}/{repo}.git"], check=True)

def push_to_github(repo):
    logging.info(f"Pushing latest changes of {repo} to GitHub...")
    subprocess.run(["git", "push", "--mirror", f"https://{GITHUB_PAT}@github.com/{GITHUB_ORG}/{repo}.git"], check=True)

def main():
    repo_slugs = read_repos_from_csv(CSV_FILE_NAME)
    logging.info(f"Repositories to migrate: {repo_slugs}")

    for repo in repo_slugs:
        logging.info(f"Processing repository: {repo}")
        
        github_repo_url = f"https://api.github.com/repos/{GITHUB_ORG}/{repo}"
        check_github_repo = requests.get(github_repo_url, headers={"Authorization": f"token {GITHUB_PAT}"})
        
        if check_github_repo.status_code == 404:
            create_github_repo(repo)
        
        if not os.path.exists(f"{repo}.git"):
            clone_repo(repo)
        
        os.chdir(f"{repo}.git")
        
        subprocess.run(["git", "fetch", "origin", "--prune"], check=True)
        subprocess.run(["git", "fetch", "--tags"], check=True)
        
        push_to_github(repo)
        
        os.chdir("..")
        logging.info(f"Repository {repo} migrated successfully.")

    logging.info("All repositories updated successfully.")

if __name__ == "__main__":
    main()
