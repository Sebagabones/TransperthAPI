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
            ];

            build-system = with pkgs.python3Packages; [
              hatch
              hatchling
            ];
          };
          default = self.packages.${system}.transperthAPI;
        }
      );
    };

}
