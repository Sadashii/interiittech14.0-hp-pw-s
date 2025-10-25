### To run

1. Clone this project locally
2. Now you can move the aadhar and pan files to sample_docs folder, and add relevant entry to uploads.csv for them to be verified
3. Build docker container with docker build -t pw-s .
4. Run docker container with docker run -it --rm -v "$(pwd)/app:/app/app" pw-s