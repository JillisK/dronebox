import Image from "next/image";

// The white band with the logos, shared by the dashboard and the login page.
// The project's own logo sits in the middle, between the two clients.
export function Masthead() {
  return (
    <header className="masthead">
      <div className="masthead-inner">
        <Image
          src="/logos/fontys.webp"
          alt="Fontys"
          width={88}
          height={48}
          className="logo logo-fontys"
        />
        <div className="masthead-project">
          <Image
            src="/logos/logo-mark.svg"
            alt="Drone sample box"
            width={48}
            height={48}
            unoptimized
            className="logo logo-project"
          />
          <span className="masthead-name" aria-hidden="true">
            Drone
            <br />
            sample box
          </span>
        </div>
        <Image
          src="/logos/interreg.png"
          alt="Interreg, European Union"
          width={205}
          height={56}
          className="logo logo-interreg"
        />
      </div>
    </header>
  );
}
