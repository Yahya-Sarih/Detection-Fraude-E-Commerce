:- encoding(utf8).
:- multifile risque/4, seuil/2, attr/3.
:- dynamic seuil/2, attr/3.

% =====================================================================
%  inconsistency_rules.pl - Famille INCOHERENCE (Douae DEHBI)
%  Projet Prolog G5 - Détection de fraude e-commerce
%
%  Idée : une commande est incohérente quand ses informations ne vont
%  pas ensemble (pays, noms, email, âge du compte).
%
%  Règle d'équipe : une famille donne au maximum 50 points.
%  -> chaque signal donne des points, on additionne, puis on plafonne
%     à 50. Une seule clause risque/4 par commande, avec toutes les
%     raisons dans la même phrase.
%
%  Entrée  : attr(IdCommande, Colonne, Valeur)   (lu, jamais écrit)
%  Sortie  : risque(IdCommande, incoherence, Points, Raison)
%  Jamais utilisés : est_fraude, type_fraude (ce sont les réponses).
%
%  Dates : date_commande et date_creation_compte peuvent être soit un
%  nombre de secondes (timestamp), soit un texte 'AAAA-MM-JJ[ HH:MM]'.
%  Les deux formats sont acceptés.
%
%  Note : nom_carte et pays_carte représentent le titulaire et le pays
%  du moyen de paiement (carte, compte PayPal ou compte bancaire).
% =====================================================================


% ---- seuils (valeurs par défaut, modifiables par le dashboard) ----

seuil(incoherence_max_points, 50).            % plafond de la famille
seuil(incoherence_min_pays_differents, 2).    % "plusieurs pays" à partir de 2
seuil(incoherence_age_compte_jours, 3).       % compte "trop récent" si < 3 jours

% Points de chaque signal
seuil(incoherence_points_un_pays, 15).        % 1 seul pays différent
seuil(incoherence_points_plusieurs_pays, 50). % 2 pays différents ou plus
seuil(incoherence_points_nom, 25).            % payeur différent du titulaire
seuil(incoherence_points_email, 10).          % email jetable
seuil(incoherence_points_compte_recent, 10).  % compte créé juste avant


% ---- connaissances fixes (préfixées) ----

incoherence_domaine_jetable(tempmail).
incoherence_domaine_jetable(yopmail).
incoherence_domaine_jetable(mailinator).
incoherence_domaine_jetable('10minutemail').

% Pays comparés au pays de facturation, avec leur nom lisible
incoherence_colonne_pays(pays_livraison, livraison).
incoherence_colonne_pays(pays_ip, 'IP').
incoherence_colonne_pays(pays_carte, carte).


% ---- helpers (préfixés) ----

% Liste des pays (livraison, IP, carte) différents de la facturation
incoherence_pays_differents(Id, Differents) :-
    attr(Id, pays_facturation, PF),
    findall(Nom=P,
            ( incoherence_colonne_pays(Col, Nom),
              attr(Id, Col, P),
              P \== PF ),
            Differents).

% Une date (nombre de secondes OU texte) -> nombre de jours
incoherence_en_jours(Valeur, Jours) :-
    number(Valeur), !,
    Jours is floor(Valeur / 86400).
incoherence_en_jours(Texte, Jours) :-
    sub_string(Texte, 0, 10, _, Date),
    split_string(Date, "-", "", [AS, MS, JS]),
    number_string(A, AS),
    number_string(M, MS),
    number_string(J, JS),
    date_time_stamp(date(A, M, J, 0, 0, 0, 0, -, -), Stamp),
    Jours is floor(Stamp / 86400).

% Âge du compte (en jours) au moment de la commande
incoherence_age_compte(Id, Age) :-
    attr(Id, date_creation_compte, DC),
    attr(Id, date_commande, DO),
    incoherence_en_jours(DC, J1),
    incoherence_en_jours(DO, J2),
    Age is J2 - J1.

% Email qui contient un domaine jetable
incoherence_email_jetable(Id, Email, Domaine) :-
    attr(Id, email, Email),
    incoherence_domaine_jetable(Domaine),
    atom_string(Domaine, DS),
    sub_string(Email, _, _, _, DS),
    !.


% ---- signaux : incoherence_signal(Id, Points, Raison) ----
% Chaque signal compte UNE fois. Les pays forment un seul signal
% gradué (1 pays ou plusieurs), donc pas de double comptage.

% Signal 1 : pays différents de la facturation (livraison, IP, carte)
incoherence_signal(Id, Points, Raison) :-
    incoherence_pays_differents(Id, Differents),
    length(Differents, N),
    N >= 1,
    seuil(incoherence_min_pays_differents, Min),
    (   N >= Min
    ->  seuil(incoherence_points_plusieurs_pays, Points)
    ;   seuil(incoherence_points_un_pays, Points)
    ),
    attr(Id, pays_facturation, PF),
    format(string(Raison),
           "~w pays différent(s) de la facturation (~w) : ~w", [N, PF, Differents]).

% Signal 2 : le payeur n'est pas le titulaire du compte
incoherence_signal(Id, Points, Raison) :-
    attr(Id, nom_compte, NCompte),
    attr(Id, nom_carte, NCarte),
    NCompte \== NCarte,
    seuil(incoherence_points_nom, Points),
    format(string(Raison),
           "payé au nom de ~w alors que le compte est au nom de ~w", [NCarte, NCompte]).

% Signal 3 : email d'un service d'adresses jetables
incoherence_signal(Id, Points, Raison) :-
    incoherence_email_jetable(Id, Email, Domaine),
    seuil(incoherence_points_email, Points),
    format(string(Raison), "email jetable (~w) : ~w", [Domaine, Email]).

% Signal 4 : compte créé juste avant la commande
incoherence_signal(Id, Points, Raison) :-
    incoherence_age_compte(Id, Age),
    seuil(incoherence_age_compte_jours, MaxAge),
    Age < MaxAge,
    seuil(incoherence_points_compte_recent, Points),
    format(string(Raison), "compte créé ~w jour(s) avant la commande", [Age]).


% ---- règle de la famille : somme des signaux, plafonnée à 50 ----

risque(Id, incoherence, Points, Raison) :-
    attr(Id, pays_facturation, _),              % parcourt chaque commande
    findall(P-R, incoherence_signal(Id, P, R), Signaux),
    Signaux \== [],                             % aucun signal -> pas de risque
    pairs_keys_values(Signaux, ListePoints, ListeRaisons),
    sum_list(ListePoints, Total),
    seuil(incoherence_max_points, Max),
    Points is min(Total, Max),
    atomic_list_concat(ListeRaisons, " ; ", RaisonAtome),
    atom_string(RaisonAtome, Raison).
