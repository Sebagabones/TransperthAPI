{
  description = "Flake for TransperthAPI";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forAllSystems =
        f:
        builtins.listToAttrs (
          map (system: {
            name = system;
            value = f system;
          }) systems
        );
    in
    {
      packages = forAllSystems (
        system:
        let
          pkgs = import nixpkgs { inherit system; };
        in
        {
          transperthAPI = pkgs.python3Packages.buildPythonPackage rec {
            pname = "transperthAPI";
            version = "0.0.1";
            pyproject = true;
            src = self;

            dependencies = with pkgs.python3Packages; [
              python-dotenv
              uvicorn
              pytest-playwright
              fastapi
              mypy
              ast-serialize
            ];

            build-system = with pkgs.python3Packages; [
              hatch
              hatch-mypyc
              hatchling
            ];
            meta = {
              description = "A web scraper based api for getting transperth train data";
              maintainers = [ ];
            };
          };
          default = self.packages.${system}.transperthAPI;
        }
      );
      devShells = forAllSystems (
        system:
        let
          pkgs = import nixpkgs { inherit system; };
        in
        {
          default = pkgs.mkShell rec {
            nativeBuildInputs = with pkgs; [
              uv
              (python314.withPackages (
                ps: with ps; [
                  python-dotenv
                  uvicorn
                  pytest-playwright
                  fastapi
                  hatch
                  hatch-mypyc
                  hatchling
                ]
              ))
              self.packages.${system}.transperthAPI
            ];

            shellHook = ''
              export PYTHONPATH=$(pwd)
            '';
          };
        }
      );
    };

}
