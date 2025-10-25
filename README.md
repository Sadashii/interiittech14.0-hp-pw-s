

### To run locally
1. Clone this project locally
2. Move the sample aadhar and pan images to app/sample_docs
3. You can now enter the combinations to test in app/uploads.csv
3. Build docker container with docker build -t pw-s .
4. Run docker container with docker run -it --rm -v "$(pwd)/app:/app/app" pw-s
5. Once finished, app/results.csv will have the results for the processed combinations