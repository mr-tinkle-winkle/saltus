{
  description = "Saltus - short, adaptive brain training";

  inputs = {
    # Overridden by the parent flake's `inputs.nixpkgs.follows`.
    nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";
  };

  outputs = { self, nixpkgs }:
    let
      forAllSystems = nixpkgs.lib.genAttrs [ "x86_64-linux" "aarch64-linux" ];

      mkSaltus = pkgs:
        let
          python = pkgs.python3;
        in
        python.pkgs.buildPythonApplication {
          pname = "saltus";
          version = "0.2.1";
          format = "pyproject";
          src = ./.;

          nativeBuildInputs = [ python.pkgs.setuptools pkgs.qt6.wrapQtAppsHook ];
          buildInputs = [
            pkgs.qt6.qtbase
            pkgs.qt6.qtwayland
            pkgs.qt6.qtmultimedia # sounds (QSoundEffect)
            pkgs.qt6.qtsvg # the app icon and the theme art
            pkgs.xcb-util-cursor
          ];
          propagatedBuildInputs = [ python.pkgs.pyside6 ];

          # The quick tests only: the rest play every drill for minutes (run `pytest` in the dev shell).
          nativeCheckInputs = [ python.pkgs.pytest ];
          checkPhase = ''
            runHook preCheck
            QT_QPA_PLATFORM=offscreen HOME=$TMPDIR python -m pytest -q tests/test_core.py tests/test_argue.py
            runHook postCheck
          '';
          pythonImportsCheck = [ "saltus" ];

          postInstall = ''
            install -Dm644 data/saltus.desktop $out/share/applications/saltus.desktop
            install -Dm644 data/saltus.svg $out/share/icons/hicolor/scalable/apps/saltus.svg
          '';

          # wrapQtApp explicitly: the hook doesn't reliably wrap Python entry-point scripts.
          dontWrapQtApps = true;
          postFixup = ''
            wrapQtApp "$out/bin/saltus" \
              --prefix PATH : ${pkgs.lib.makeBinPath [ pkgs.pipewire pkgs.pulseaudio ]}
          '';

          meta = {
            description = "Short, adaptive brain training";
            homepage = "https://github.com/mr-tinkle-winkle/saltus";
            platforms = pkgs.lib.platforms.linux;
            mainProgram = "saltus";
          };
        };
    in
    {
      packages = forAllSystems (system: {
        default = mkSaltus (import nixpkgs { inherit system; });
      });

      apps = forAllSystems (system: {
        default = { type = "app"; program = "${self.packages.${system}.default}/bin/saltus"; };
      });

      devShells = forAllSystems (system:
        let pkgs = import nixpkgs { inherit system; };
        in {
          default = pkgs.mkShell {
            packages = [
              (pkgs.python3.withPackages (ps: [ ps.pyside6 ps.pytest ]))
              pkgs.qt6.qtbase pkgs.qt6.qtwayland pkgs.qt6.qtmultimedia
            ];
            shellHook = ''
              export QT_PLUGIN_PATH="${pkgs.qt6.qtbase}/lib/qt-6/plugins:${pkgs.qt6.qtwayland}/lib/qt-6/plugins:${pkgs.qt6.qtmultimedia}/lib/qt-6/plugins''${QT_PLUGIN_PATH:+:$QT_PLUGIN_PATH}"
            '';
          };
        });

      nixosModules.default = { config, lib, pkgs, ... }:
        let
          cfg = config.services.saltus;
          pkg = self.packages.${pkgs.stdenv.hostPlatform.system}.default;
        in
        {
          options.services.saltus = {
            enable = lib.mkEnableOption "Saltus (brain training)";
            user = lib.mkOption {
              type = lib.types.nullOr lib.types.str;
              default = null;
              description = "User to install Saltus for. Null installs it for everyone.";
            };
          };

          # Nothing runs in the background, so this only installs the app.
          config = lib.mkIf cfg.enable {
            environment.systemPackages = lib.mkIf (cfg.user == null) [ pkg ];
            users.users = lib.mkIf (cfg.user != null) { ${cfg.user}.packages = [ pkg ]; };
          };
        };
    };
}
