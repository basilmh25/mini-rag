# mini-rag

## requirements

- python 3.8 or later

#### install python using miniconda
1) Download and install Miniconda from [here](https://docs.conda.io/en/latest/miniconda.html).
2) Create a new conda environment with Python 3.8:
```bash
conda create -n myenv python=3.8
```
3) Activate the new environment:
```bash
conda activate myenv
```
#### (Optional) Setup you command line interface for better readability

```bash
export PS1="\[\033[01;32m\]\u@\h:\w\n\[\033[00m\]\$ "
```
## Installation
#### Install the required packages
```bash
pip install -r requirements.txt
```
### Setup the environment variables

```bash
$ cp .env.example .env
```

Set your environment variables in the `.env` file. Like `OPENAI_API_KEY` value.
## Run the FastAPI server

```bash
$ uvicorn main:app --reload 
```

## POSTMAN Collection

Download the POSTMAN collection from [/assets/mini-rag-app.postman_collection.json](/assets/postman_mini-rag-app.json)
